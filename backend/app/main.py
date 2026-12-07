"""FastAPI app — Wave 2: auth, profile, history, guided intake, research suite, drafts.

Wave-1 routes (/api/health, /api/search, /api/credibility, /api/export) retained.
All /api/* routes except /api/health require Authorization: Bearer <token>.
"""
from __future__ import annotations

import logging
import math
import os
import re
import threading
import time
from collections import defaultdict, deque
from typing import Any
from urllib.parse import urlparse

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from .no_nul import NoNulModel  # QA-022

from .langdetect import detect_language, translate_text  # M8b B7/poin 21
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session as OrmSession

from .auth import authenticate, create_session, create_user, hash_password
from .credibility import score_paper
from .scoring import score_paper_v2
from .db import (
    CitationStat,
    PaperDraft,
    PrismaStage,
    Profile as ProfileRow,
    ResearchTopic,
    SessionLocal,
    Session as SessionRow,
    TopicJournal,
    User,
    init_db,
)
from .drafts import SECTION_KEYS, build_scaffold, draft_from_row, format_reference
from .models import (
    AuthResponse,
    CredibilityRequest,
    CredibilityResult,
    DraftCreateRequest,
    DraftPatchRequest,
    DraftResponse,
    ExportResponse,
    HealthResponse,
    HistoryResponse,
    IntakeResponse,
    LoginRequest,
    Paper,
    PrismaOut,
    ProfileRequest,
    ProfileResponse,
    SearchRequest,
    SearchResponse,
    SignupRequest,
    StartResearchRequest,
    StartResearchResponse,
    SummaryResponse,
    TopicDetailResponse,
    TopicOut,
)
from .research import ilmu_chat, papers_per_year, prisma_pipeline, prisma_counts, summarize
from .sources import citation_chain_expansion, compose_query, dedup, guided_fetch, unpaywall_enrich

load_dotenv()  # backend/.env for local dev; real env vars win

DEFAULT_CORS = ",".join([
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3111",
    "http://127.0.0.1:3111",
])
_origins = [o.strip() for o in os.environ.get("CORS_ORIGINS", DEFAULT_CORS).split(",") if o.strip()]

# API8/API9: docs off unless ENABLE_API_DOCS=1 (default off in prod).
_docs = os.environ.get("ENABLE_API_DOCS") == "1"
app = FastAPI(
    title="Studex API",
    docs_url="/docs" if _docs else None,
    redoc_url="/redoc" if _docs else None,
    openapi_url="/openapi.json" if _docs else None,
)

# Wave 4 routers (M-A/M-B/M-C)
from .me import router as me_router  # noqa: E402
from .pdfstudio import router as pdfstudio_router  # noqa: E402
from .chatpdf import router as chatpdf_router  # noqa: E402
from .media import router as media_router  # noqa: E402
from .matrix import router as matrix_router  # noqa: E402
from .research_assistant import router as research_router  # noqa: E402
from .advisor import router as advisor_router  # noqa: E402
from .projects import router as projects_router  # noqa: E402
from .paper_ai import router as paper_ai_router  # noqa: E402
from .synthesis import router as synthesis_router  # noqa: E402
from .library import router as library_router  # noqa: E402
from .autopilot_routes import router as autopilot_router  # noqa: E402
from .autopilot_sources import router as autopilot_sources_router  # noqa: E402

app.include_router(pdfstudio_router)
app.include_router(chatpdf_router)
app.include_router(media_router)
app.include_router(matrix_router)
app.include_router(research_router)
app.include_router(advisor_router)
app.include_router(projects_router)
app.include_router(paper_ai_router)
app.include_router(synthesis_router)
app.include_router(library_router)
app.include_router(autopilot_router)
app.include_router(autopilot_sources_router)
app.include_router(me_router)
from .account import router as account_router  # noqa: E402
app.include_router(account_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,  # CORS_ORIGINS env, default localhost:3000
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API8: security headers on every response. Added last => outermost, so CORS
# rejections and 404s get them too. Pure ASGI (no BaseHTTPMiddleware) keeps
# FileResponse streaming intact.
_SECURITY_HEADERS = [
    (b"strict-transport-security", b"max-age=31536000"),  # QA-003: turunkan dari 63072000+includeSubDomains (2y, situdex.space punya host lain di zona) ke nilai kontrak 1y tanpa subdomain
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"no-referrer"),
]


class _SecurityHeaders:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def _send(msg):
            if msg["type"] == "http.response.start":
                names = {k.lower() for k, _ in msg.get("headers", [])}
                msg["headers"] = list(msg.get("headers", [])) + [
                    h for h in _SECURITY_HEADERS if h[0] not in names]
            await send(msg)

        await self.app(scope, receive, _send)


app.add_middleware(_SecurityHeaders)


# ---- F1: ephemeral cleanup scheduler (best-effort background thread) ----

_cleanup_stop = threading.Event()
log = logging.getLogger(__name__)


def _cleanup_loop() -> None:
    from .pdfstudio import cleanup_expired_files

    while not _cleanup_stop.wait(3600):  # every hour
        try:
            cleanup_expired_files()
        except Exception:
            # audit T4: never crash the thread, but make failures visible
            log.exception("studex cleanup thread failed")


@app.on_event("startup")
def _startup() -> None:
    init_db()
    if os.environ.get("STUDX_CLEANUP_DISABLED") != "1":
        _cleanup_stop.clear()
        threading.Thread(target=_cleanup_loop, daemon=True, name="studex-cleanup").start()
    # W19: autopilot background worker (resume interrupted runs from DB state)
    if os.environ.get("STUDX_AUTOPILOT_DISABLED") != "1":
        from .autopilot_worker import start_worker

        start_worker()
    # BUG3: STT background job queue worker (resume/requeue interrupted jobs)
    if os.environ.get("STUDX_STT_DISABLED") != "1":
        from .media_worker import start_worker as stt_start_worker

        stt_start_worker()


@app.on_event("shutdown")
def _shutdown() -> None:
    _cleanup_stop.set()
    if os.environ.get("STUDX_AUTOPILOT_DISABLED") != "1":
        from .autopilot_worker import stop_worker

        stop_worker()
    if os.environ.get("STUDX_STT_DISABLED") != "1":
        from .media_worker import stop_worker as stt_stop_worker

        stt_stop_worker()


# ---- Auth dependency ----

_bearer = HTTPBearer(auto_error=False)


def current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> User:
    if creds is None or not creds.credentials:
        raise HTTPException(status_code=401, detail="Missing bearer token")
    db = SessionLocal()
    try:
        from .auth import user_for_token
        from .neon_auth import NeonAuthError, resolve_token

        try:
            user = resolve_token(db, creds.credentials)
        except NeonAuthError as e:
            raise HTTPException(status_code=401, detail=str(e))
        if user is None:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
        db.add(user)  # re-attach for request lifetime
        return user
    finally:
        db.close()


def _profile_of(db: OrmSession, user: User) -> ProfileRow:
    p = db.scalar(select(ProfileRow).where(ProfileRow.user_id == user.id))
    if p is None:
        raise HTTPException(status_code=400, detail="Profile not set — complete onboarding first")
    return p


# ---- Wave 1 routes (retained) ----

@app.get("/health")
def health_root() -> dict:
    """Liveness untuk deploy/update.sh (tanpa auth, tanpa DB)."""
    return {"status": "ok"}


@app.get("/api/health")
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@app.get("/api/filetypes")
def filetypes() -> dict:
    """M3 (E-12): allow-list publik — metadata ext + max_mb saja, tanpa
    auth, tanpa rahasia. Source of truth: app/filetypes.py."""
    from .filetypes import endpoint_body

    return endpoint_body()


# ---- M8 (RUN_ID=71672d6c): target konversi/transkripsi utk pop-up FE ----


@app.get("/api/convert/targets")
def convert_targets(ext: str = Query(min_length=1, max_length=8),
                    user: User = Depends(current_user)) -> dict:
    from .filetypes import targets_body

    try:
        return targets_body("convert", ext)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@app.get("/api/transcribe/targets")
def transcribe_targets(ext: str = Query(min_length=1, max_length=8),
                        user: User = Depends(current_user)) -> dict:
    from .filetypes import targets_body

    try:
        return targets_body("transcribe", ext)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


# ---- M8b poin 21 (RUN_ID=473942a4): POST /api/ask-relevance ----


class AskRelevancePaper(NoNulModel):
    """Paper yang ditanyakan: judul wajib; abstrak/DOI/link opsional."""

    title: str = Field(min_length=1, max_length=500)
    abstract: str | None = Field(default=None, max_length=20_000)
    doi: str | None = Field(default=None, max_length=256)
    link: str | None = Field(default=None, max_length=2000)
    language: str | None = Field(default=None, max_length=16)


class AskRelevanceRequest(NoNulModel):
    query: str = Field(min_length=1, max_length=500)  # topik/queries project
    paper: AskRelevancePaper


@app.post("/api/ask-relevance")
def ask_relevance(req: AskRelevanceRequest,
                  user: User = Depends(current_user)) -> dict:
    """Poin 21: tanya relevansi satu referensi vs topik SEBELUM masuk
    workspace. Deterministik (reranker + alasan konsep), tanpa LLM.

    M8b-3 F4: rate limit per-user (jalur ber-egress bila translate aktif).

    Kontrak: {relevant, relevance_score, reasons[], covered_concepts[],
    missing[], recommendation: 'include'|'skip', language, translated}.
    """
    from .relevance import score_relevance
    from .rate_limit import ask_rate_check

    ask_rate_check(user.id)  # M8b-3 F4

    title, abstract = req.paper.title, req.paper.abstract or ""
    lang = (req.paper.language or
            detect_language(title + " " + abstract))
    translated = None
    if lang != "en":
        t = translate_text(title, "en")
        a = translate_text(abstract, "en") if abstract.strip() else None
        translated = {"title": t, "abstract": a}
        # relevansi dihitung pada teks gabungan asli+terjemahan supaya
        # konsep EN query tetap tertangkap di paper non-EN (B7+B4).
        # Tanpa LLM, terjemahan = teks asli (fallback jujur); skor
        # dihitung dari teks asli — tetap deterministik.
        title_for_rel = title if t["mode"] == "fallback" else t["text"]
        abs_for_rel = abstract if (a is None or a["mode"] == "fallback") \
            else a["text"]
        if a is None and abstract.strip():
            abs_for_rel = abstract
        abstract = abs_for_rel if abstract.strip() else ""
        title_rel = (title + " " + title_for_rel).strip()
    else:
        title_rel = title
    r = score_relevance(req.query, title_rel, abstract or None)
    concepts = _concepts_of(req.query)
    covered, missing = [], []
    matched = set(r.get("matched_terms") or [])
    for c in concepts:
        if c in matched or any(m.startswith(c) for m in matched):
            covered.append(c)
        else:
            missing.append(c)
    reasons: list[str] = []
    if covered:
        reasons.append(
            f"Konsep topik yang tercakup: {', '.join(covered)}.")
    if missing:
        reasons.append(
            f"Konsep topik yang belum tercakup: {', '.join(missing)}. "
            "Judul/abstrak paper tidak memuat konsep ini.")
    reasons.append(f"Skor relevansi deterministik: {r['score']}/100 "
                   f"(cakupan konsep {r['covered']}/{r['required']}).")
    relevant = bool(r["passes"])
    if not relevant:
        reasons.append(
            "Rekomendasi: cari referensi lain — paper ini tidak memuat "
            "konsep topik cukup banyak untuk dipakai.")
    rec = "include" if relevant else "skip"
    if not relevant and r["covered"] > 0:
        rec = "skip"
        reasons.append(
            f"Paper memuat {r['covered']} konsep tapi ambang minimal "
            f"{r['required']} — jarak konsepnya jauh.")
    return {"relevant": relevant,
            "relevance_score": r["score"],
            "reasons": reasons,
            "covered_concepts": covered,
            "missing": missing,
            "recommendation": rec,
            "language": lang or "en",
            "translated": translated}


def _concepts_of(query: str) -> list[str]:
    from .relevance import _concepts

    return _concepts(query)


@app.post("/api/search")
def search(req: SearchRequest, user: User = Depends(current_user)) -> SearchResponse:
    import asyncio

    profile_row = _profile_of(SessionLocal(), user)
    # S1 B1: query non-EN diterjemahkan ke EN sebelum guided_fetch (bug
    # recall query ID/BM); fallback jujur (mode != llm atau error) = query
    # asli (perilaku lama). research_topic = teks EN; original_query dipegang
    # supaya respons query tetap query ASLI.
    translated_query: str | None = None
    detected_lang: str | None = None
    topic = req.query
    try:
        detected_lang = detect_language(req.query)
        if detected_lang != "en":
            t = translate_text(req.query, "en")
            if t.get("mode") == "llm" and (t.get("text") or "").strip():
                topic = t["text"].strip()
                translated_query = topic
    except Exception:  # noqa: BLE001 — fallback query asli, jangan gagalkan search
        translated_query = None
    # S1 B1: preferred_language TIDAK diteruskan — default-nya "en" sehingga
    # akan mengembalikan filter language:en yang baru dihapus. field/level
    # tetap "" (perilaku lama endpoint ini).
    profile = {"research_topic": topic, "field": "", "level": "",
               "original_query": req.query}
    fetched = asyncio.run(guided_fetch(profile, limit=req.limit))
    results = [
        p.model_copy(update={"credibility": score_paper(p)})
        for p in fetched["papers"]
    ]
    # UX-BE S1: reason mentah (429/rate limited/HTTP xxx) tidak dikirim ke FE;
    # dipetakan ke pesan ramah di respons saja (log internal tetap jujur).
    return SearchResponse(query=req.query, results=results,
                          translated_query=translated_query,
                          detected_language=detected_lang,
                          source_errors=[{"source": e.get("source", ""),
                                          "reason": _friendly_source_reason(e.get("reason", ""))}
                                         for e in fetched.get("source_errors", [])],
                          queries=fetched.get("queries", []))


def _friendly_source_reason(reason: str) -> str:
    """UX-BE S1: pesan ramah untuk source_errors (teknis mentah ke log saja)."""
    low = (reason or "").lower()
    if "429" in low or "rate limit" in low:
        return "temporarily unavailable, showing results from other sources"
    if low.startswith("http"):
        return "temporarily unavailable, showing results from other sources"
    if "timeout" in low:
        return "temporarily unavailable, showing results from other sources"
    return reason or "temporarily unavailable, showing results from other sources"


@app.post("/api/credibility")
def credibility(paper: CredibilityRequest, user: User = Depends(current_user)) -> dict:
    """W13: old rubric retained; adds score_v2 (breakdown + tier + custom weights).

    Custom weights/recency_preference only affect score_v2 in THIS response —
    nothing is persisted here.
    """
    result = score_paper(paper)
    v2 = score_paper_v2(paper, weights=paper.weights, recency_preference=paper.recency_preference)
    # merge: return old CredibilityResult fields + score_v2 dict
    out = result.model_dump()
    out["score_v2"] = v2.model_dump()
    return out


@app.get("/api/export")
def export(format: str = "md", user: User = Depends(current_user),
           paper_id: str | None = None, title: str | None = None,
           authors: str | None = None, year: int | None = None,
           doi: str | None = None, url: str | None = None) -> ExportResponse:
    # S1W4 FIX4: pdf tetap 501 jujur — requirements hanya punya PyMuPDF
    # (bukan generator teks fpdf/reportlab); jangan tambah dependency.
    if format == "pdf":
        raise HTTPException(status_code=501, detail="PDF export not implemented yet")
    if format != "md":
        raise HTTPException(status_code=400, detail="format must be 'md' or 'pdf'")
    # Per-paper (detail F2): title diset -> export SATU paper itu, bukan
    # ResearchTopic terbaru. Kontrak FE mengikuti param ini.
    if title:
        lines = [f"# {title}", ""]
        if authors:
            lines.append(f"- Authors: {authors}")
        if year is not None:
            lines.append(f"- Year: {year}")
        if doi:
            lines.append(f"- DOI: {doi}")
        if url:
            lines.append(f"- URL: {url}")
        if paper_id:
            lines.append(f"- Paper ID: {paper_id}")
        lines.append("")
        return ExportResponse(filename="paper.md", content="\n".join(lines))
    db = SessionLocal()
    try:
        topics = db.scalars(
            select(ResearchTopic).where(ResearchTopic.user_id == user.id)
            .order_by(ResearchTopic.created_at.desc())
        ).all()
        if not topics:
            raise HTTPException(status_code=404, detail="No search results to export")
        topic = topics[0]
        journals = topic.journals
        lines = ["# Studex Research Report", "", f"Topic: {topic.title}", f"Query: {topic.derived_query}", ""]
        for j in journals:
            c = j.credibility_rubric or {}
            lines += [
                f"## {j.title}", "",
                f"- Authors: {', '.join(j.authors or [])}",
                f"- Year: {j.year}",
                f"- Citations: {j.citation_count}",
                f"- DOI: {j.doi or 'N/A'}",
                f"- PRISMA stage: {j.prisma_stage}",
                f"- Credibility score: {c.get('score', 'N/A')}/100", "",
            ]
        return ExportResponse(filename="studex-report.md", content="\n".join(lines))
    finally:
        db.close()


# ---- SA-03: in-memory rate limit for login/signup ----
# ponytail: ceiling = per-process memory (resets on restart, not shared across
# instances/workers). Upgrade to Redis (INCR+EXPIRE) when running multi-instance.
RATE_LIMIT_MAX = 10
RATE_LIMIT_WINDOW = 60.0
_hits: dict[tuple[str, str], deque] = defaultdict(deque)
_hits_lock = threading.Lock()


def _client_ip(request: Request) -> str:
    # TRUSTED_PROXY_HOPS = proxies that append to X-Forwarded-For in front of us.
    # Take the Nth entry from the right; leftmost entries are client-spoofable.
    xff = [p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()]
    hops = max(1, int(os.environ.get("TRUSTED_PROXY_HOPS") or 1))
    if xff:
        return xff[max(0, len(xff) - hops)]
    return request.client.host if request.client else "unknown"


def auth_rate_limit(request: Request) -> None:
    now = time.monotonic()
    key = (_client_ip(request), request.url.path)
    with _hits_lock:
        if len(_hits) > 10_000:  # bound memory under IP churn
            for k in [k for k, q in _hits.items() if not q or now - q[-1] >= RATE_LIMIT_WINDOW]:
                del _hits[k]
        q = _hits[key]
        while q and now - q[0] >= RATE_LIMIT_WINDOW:
            q.popleft()
        if len(q) >= RATE_LIMIT_MAX:
            wait = max(1, math.ceil(RATE_LIMIT_WINDOW - (now - q[0])))
            raise HTTPException(status_code=429, detail="Too many requests",
                                headers={"Retry-After": str(wait)})
        q.append(now)


# ---- F06: auth + profile ----

@app.post("/api/auth/signup", status_code=201, dependencies=[Depends(auth_rate_limit)])
def signup(req: SignupRequest) -> AuthResponse:
    if "@" not in req.email:
        raise HTTPException(status_code=422, detail="Invalid email")
    db = SessionLocal()
    try:
        if db.scalar(select(User).where(User.email == req.email.strip().lower())):
            # QA-015: netral — jangan bocorkan bahwa email sudah terdaftar
            # (account enumeration). 409 generik, tanpa menyebut email.
            raise HTTPException(status_code=409, detail="Signup failed — please try again or contact support")
        user = create_user(db, req.email, req.password, req.name)
        token = create_session(db, user.id)
        return AuthResponse(token=token, user_id=user.id, email=user.email)
    finally:
        db.close()


@app.post("/api/auth/login", dependencies=[Depends(auth_rate_limit)])
def login(req: LoginRequest) -> AuthResponse:
    db = SessionLocal()
    try:
        user = authenticate(db, req.email, req.password)
        if user is None:
            raise HTTPException(status_code=401, detail="Invalid email or password")
        token = create_session(db, user.id)
        return AuthResponse(token=token, user_id=user.id, email=user.email)
    finally:
        db.close()


@app.post("/api/auth/logout")
def logout(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> dict:
    """M-4: server-side logout — deletes the session row; token becomes invalid.
    D1 (design-review 2026-12-05): token JWT Neon (3 segmen) tidak punya baris
    sessions — cabut via denylist in-memory neon_auth, bukan delete_session."""
    if creds is None or not creds.credentials:
        raise HTTPException(status_code=401, detail="Missing bearer token")
    db = SessionLocal()
    try:
        from .auth import delete_session
        from .neon_auth import is_jwt_shape, revoke_neon_token

        if is_jwt_shape(creds.credentials):
            revoke_neon_token(creds.credentials)
            return {"ok": True}
        if not delete_session(db, creds.credentials):
            raise HTTPException(status_code=401, detail="Invalid or expired token")
        return {"ok": True}
    finally:
        db.close()


@app.post("/api/profile", response_model=ProfileResponse)
def save_profile(req: ProfileRequest, user: User = Depends(current_user)) -> ProfileResponse:
    db = SessionLocal()
    try:
        p = db.scalar(select(ProfileRow).where(ProfileRow.user_id == user.id))
        if p is None:
            p = ProfileRow(user_id=user.id)
            db.add(p)
        for k in ("field", "department", "research_topic", "level", "study_year", "preferred_language"):
            setattr(p, k, getattr(req, k))
        p.extra_answers = req.extra_answers
        # S1b #6: mirror ke User HANYA bila field dikirim — klien lama
        # tanpa field ini tidak menimpa pengaturan nickname user.
        sent = req.model_dump(exclude_unset=True)
        if "nickname" in sent or "use_nickname" in sent:
            urow = db.get(User, user.id)
            if urow is not None:
                if "nickname" in sent:
                    urow.nickname = sent["nickname"]  # "" sudah -> None di validator
                if "use_nickname" in sent:
                    urow.use_nickname = sent["use_nickname"]
        db.commit()
        db.refresh(p)
        return get_profile(user=user)
    finally:
        db.close()


@app.get("/api/profile", response_model=ProfileResponse)
def get_profile(user: User = Depends(current_user)) -> ProfileResponse:
    db = SessionLocal()
    try:
        p = db.scalar(select(ProfileRow).where(ProfileRow.user_id == user.id))
        if p is None:
            raise HTTPException(status_code=404, detail="Profile not found")
        # S1b #6: muat ulang baris User dari DB — objek Depends(current_user)
        # bisa basi relatif terhadap commit save_profile (expire_on_commit=False).
        urow = db.get(User, user.id) or user
        return ProfileResponse(
            user_id=user.id, field=p.field, department=p.department,
            research_topic=p.research_topic, level=p.level, study_year=p.study_year,
            preferred_language=p.preferred_language, extra_answers=p.extra_answers,
            # S1b #6: nickname kanonik di users; use None -> True
            nickname=getattr(urow, "nickname", None),
            use_nickname=True if getattr(urow, "use_nickname", None) is None
            else bool(urow.use_nickname),
        )
    finally:
        db.close()


# ---- F05: history ----

@app.get("/api/history", response_model=HistoryResponse)
def history(
    user: User = Depends(current_user),
    recent: bool | None = None,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=25),
) -> HistoryResponse:
    if size not in (25, 50, 100):
        raise HTTPException(status_code=422, detail="size must be 25, 50, or 100")
    db = SessionLocal()
    try:
        q = select(ResearchTopic).where(ResearchTopic.user_id == user.id).order_by(ResearchTopic.created_at.desc())
        total = db.scalar(select(func.count()).select_from(ResearchTopic).where(ResearchTopic.user_id == user.id)) or 0
        if recent:
            rows = db.scalars(q.limit(5)).all()
            return HistoryResponse(items=[_topic_out(t) for t in rows], total=total, page=1, size=min(total, 5), pages=1)
        rows = db.scalars(q.offset((page - 1) * size).limit(size)).all()
        pages = math.ceil(total / size) if total else 0
        return HistoryResponse(items=[_topic_out(t) for t in rows], total=total, page=page, size=size, pages=pages)
    finally:
        db.close()


def _topic_out(t: ResearchTopic) -> TopicOut:
    return TopicOut(
        id=t.id, title=t.title, purpose=t.purpose, derived_query=t.derived_query,
        status=t.status, created_at=t.created_at.isoformat() if t.created_at else None,
    )


def _journal_out(j: TopicJournal) -> dict:
    return {
        "id": j.id, "title": j.title, "authors": j.authors or [], "year": j.year,
        "citation_count": j.citation_count, "is_retracted": j.is_retracted,
        "doi": j.doi, "source": j.source, "source_url": j.source_url,
        "journal": j.journal, "credibility_rubric": j.credibility_rubric,
        "prisma_stage": j.prisma_stage,
        # W13 F3: explainable score persistence
        "score_breakdown": j.score_breakdown, "score_tier": j.score_tier,
        # W13 F2: discovery fields
        "doc_type": j.doc_type, "language": j.language, "oa_url": j.oa_url,
        # W14 F5: abstract for per-paper AI
        "abstract": j.abstract,
        # W13 F3: hidden flag for retracted (frontend toggle)
        "hidden": bool(j.is_retracted),
    }


@app.get("/api/topics/{topic_id}", response_model=TopicDetailResponse)
def topic_detail(topic_id: str, user: User = Depends(current_user)) -> TopicDetailResponse:
    db = SessionLocal()
    try:
        topic = db.get(ResearchTopic, topic_id)
        if topic is None or topic.user_id != user.id:
            raise HTTPException(status_code=404, detail="Topic not found")
        prisma = [
            {"stage": s.stage, "count": s.count, "exclude_reasons": s.exclude_reasons or []}
            for s in sorted(topic.prisma_stages, key=lambda s: s.stage)
        ]
        stats = topic.citation_stats
        hist = stats.histogram if stats else None
        draft = topic.draft
        return TopicDetailResponse(
            topic=_topic_out(topic),
            journals=[_journal_out(j) for j in topic.journals],
            prisma=prisma,
            citation_stats=hist,
            draft_id=draft.id if draft else None,
        )
    finally:
        db.close()


# ---- F01b: guided intake ----

@app.post("/api/intake", response_model=IntakeResponse)
async def intake(user: User = Depends(current_user)) -> IntakeResponse:
    db = SessionLocal()
    try:
        p = _profile_of(db, user)
        fetched = await guided_fetch({
            "research_topic": p.research_topic, "field": p.field,
            "department": p.department, "level": p.level,
        }, limit=20)
        papers = [p2.model_copy(update={"credibility": score_paper(p2)}) for p2 in fetched["papers"]]
        return IntakeResponse(
            derived_query=fetched["query"], sources_used=fetched["sources_used"],
            papers=papers, errors=fetched["errors"],
        )
    finally:
        db.close()


# ---- F07: research suite ----

PURPOSE_OPTIONS = ["assignment", "literature_review", "thesis_chapter", "presentation"]


@app.post("/api/research/start", response_model=StartResearchResponse, status_code=201)
def research_start(req: StartResearchRequest, user: User = Depends(current_user)) -> StartResearchResponse:
    db = SessionLocal()
    try:
        p = _profile_of(db, user)
        topic = ResearchTopic(
            user_id=user.id,
            title=req.title or p.research_topic or "Untitled research",
            purpose=req.purpose,
            derived_query="",
            status="created",
        )
        db.add(topic)
        db.commit()
        db.refresh(topic)
        return StartResearchResponse(id=topic.id, purpose=topic.purpose, purpose_options=PURPOSE_OPTIONS)
    finally:
        db.close()


@app.post("/api/research/{topic_id}/run")
async def research_run(topic_id: str, user: User = Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        topic = db.get(ResearchTopic, topic_id)
        if topic is None or topic.user_id != user.id:
            raise HTTPException(status_code=404, detail="Topic not found")
        p = _profile_of(db, user)
        profile = {
            "research_topic": p.research_topic, "field": p.field,
            "department": p.department, "level": p.level,
        }

        fetched = await guided_fetch(profile, limit=100)
        papers = fetched["papers"]
        # QA-040: identified = total record dari sumber SEBELUM dedup.
        # guided_fetch sudah dedup di internalnya; identified dihitung dari
        # per_source counts + duplicates yang dibuang guided_fetch sendiri.
        per_source_total = sum(v.get("count") or 0
                               for v in (fetched.get("per_source") or {}).values())
        guided_dupes = fetched.get("duplicates_removed", 0)
        identified_total = per_source_total or (len(papers) + guided_dupes)
        chain_dupes = 0
        rubric = {p2.id: score_paper(p2) for p2 in papers}
        rows = prisma_pipeline(papers, profile, rubric)
        stages = prisma_counts(rows, guided_dupes, identified=identified_total)

        # W13 F2: citation-chain depth-1 from top-3 seeds (by citation count)
        seeds = sorted(papers, key=lambda p: p.citation_count or 0, reverse=True)[:3]
        chain = await citation_chain_expansion(seeds, max_extra=30)
        if chain:
            # QA-040: chain paper di-dedup ulang melawan set existing —
            # chain bisa memuat duplikat DOI/title dari hasil pencarian
            # (117 unik + 2 duplikat = 119 tidak koheren).
            merged_all = papers + chain
            papers, chain_dupes = dedup(merged_all)
            identified_total += len(chain)
            rubric = {p2.id: score_paper(p2) for p2 in papers}
            rows = prisma_pipeline(papers, profile, rubric)
        stages = prisma_counts(rows, guided_dupes + chain_dupes,
                               identified=identified_total)
        # W13 F2: Unpaywall OA enrichment (best-effort, silent skip)
        await unpaywall_enrich(papers)

        # reset prior run data
        db.execute(delete(TopicJournal).where(TopicJournal.topic_id == topic.id))
        db.execute(delete(PrismaStage).where(PrismaStage.topic_id == topic.id))
        db.execute(delete(CitationStat).where(CitationStat.topic_id == topic.id))

        journal_rows: list[TopicJournal] = []
        for paper, stage, reasons in rows:
            c = rubric.get(paper.id)
            v2 = score_paper_v2(paper)
            j = TopicJournal(
                topic_id=topic.id,
                title=paper.title, authors=paper.authors, year=paper.year,
                citation_count=paper.citation_count, is_retracted=paper.is_retracted,
                doi=paper.doi, source=paper.source, source_url=paper.source_url,
                journal=paper.journal, publisher=paper.publisher,
                credibility_rubric=c.model_dump() if c else None,
                prisma_stage=stage,
                score_breakdown=v2.model_dump(), score_tier=v2.tier,
                doc_type=paper.doc_type, language=paper.language, oa_url=paper.oa_url,
                abstract=paper.abstract,
            )
            db.add(j)
            journal_rows.append(j)
        for s in stages.values():
            db.add(PrismaStage(topic_id=topic.id, stage=s["stage"], count=s["count"], exclude_reasons=s["exclude_reasons"]))
        included = [j for j in journal_rows if j.prisma_stage == "included"]
        hist = papers_per_year(journal_rows)
        db.add(CitationStat(topic_id=topic.id, year=None, paper_count=len(included), histogram=hist))
        topic.derived_query = fetched["query"]
        topic.status = "completed"
        db.commit()
        for j in journal_rows:
            db.refresh(j)

        return {
            "topic_id": topic.id,
            "derived_query": fetched["query"],
            "sources_used": fetched["sources_used"],
            "errors": fetched["errors"],
            "prisma": [stages[k] for k in ("identified", "duplicates_removed", "screened", "eligible", "included")],
            "journals": [_journal_out(j) for j in journal_rows],
            "citation_stats": hist,
        }
    finally:
        db.close()


@app.get("/api/research/{topic_id}/prisma", response_model=PrismaOut)
def research_prisma(topic_id: str, user: User = Depends(current_user)) -> PrismaOut:
    db = SessionLocal()
    try:
        topic = _owned_topic(db, user, topic_id)
        order = {"identified": 0, "duplicates_removed": 1, "screened": 2, "eligible": 3, "included": 4}
        stages = sorted(topic.prisma_stages, key=lambda s: order.get(s.stage, 9))
        return PrismaOut(stages=[
            {"stage": s.stage, "count": s.count, "exclude_reasons": s.exclude_reasons or []} for s in stages
        ])
    finally:
        db.close()


@app.get("/api/research/{topic_id}/citations")
def research_citations(topic_id: str, user: User = Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        topic = _owned_topic(db, user, topic_id)
        stats = topic.citation_stats
        if stats is None:
            raise HTTPException(status_code=404, detail="No citation stats — run research first")
        return {"topic_id": topic.id, "histogram": stats.histogram or {}}
    finally:
        db.close()


@app.get("/api/research/{topic_id}/summary", response_model=SummaryResponse)
async def research_summary(topic_id: str, user: User = Depends(current_user)) -> SummaryResponse:
    db = SessionLocal()
    try:
        topic = _owned_topic(db, user, topic_id)
        included = [j for j in topic.journals if j.prisma_stage == "included"]
        result = await summarize(included, topic.title)
        if result is None:
            return SummaryResponse(topic_id=topic.id, summary=None, reason="no_included_journals", claims=[])
        return SummaryResponse(topic_id=topic.id, summary=result["summary"], reason=result["reason"], claims=result["claims"])
    finally:
        db.close()


def _owned_topic(db: OrmSession, user: User, topic_id: str) -> ResearchTopic:
    topic = db.get(ResearchTopic, topic_id)
    if topic is None or topic.user_id != user.id:
        raise HTTPException(status_code=404, detail="Topic not found")
    return topic


# ---- F08: paper drafts ----

@app.post("/api/research/{topic_id}/draft", response_model=DraftResponse, status_code=201)
def create_draft(topic_id: str, req: DraftCreateRequest, user: User = Depends(current_user)) -> DraftResponse:
    db = SessionLocal()
    try:
        topic = _owned_topic(db, user, topic_id)
        if topic.draft is not None:
            raise HTTPException(status_code=409, detail="Draft already exists for this topic")
        if topic.status != "completed":
            raise HTTPException(status_code=400, detail="Run research before generating a draft")
        included = [j for j in topic.journals if j.prisma_stage == "included"]
        prisma = {
            s.stage: {"stage": s.stage, "count": s.count, "exclude_reasons": s.exclude_reasons or []}
            for s in topic.prisma_stages
        }
        stats = topic.citation_stats
        scaffold = build_scaffold(included, prisma, stats.histogram if stats else None, topic.title, req.style)
        draft = PaperDraft(
            topic_id=topic.id, style=req.style,
            sections=scaffold["sections"], citations=scaffold["citations"],
        )
        db.add(draft)
        db.commit()
        db.refresh(draft)
        return DraftResponse(
            id=draft.id, topic_id=draft.topic_id, style=draft.style,
            sections=draft.sections, citations=draft.citations,
            created_at=draft.created_at.isoformat(), updated_at=draft.updated_at.isoformat(),
        )
    finally:
        db.close()


@app.get("/api/drafts/{draft_id}", response_model=DraftResponse)
def get_draft(draft_id: str, user: User = Depends(current_user)) -> DraftResponse:
    db = SessionLocal()
    try:
        draft = db.get(PaperDraft, draft_id)
        if draft is None or draft.topic is None or draft.topic.user_id != user.id:
            raise HTTPException(status_code=404, detail="Draft not found")
        return DraftResponse(
            id=draft.id, topic_id=draft.topic_id, style=draft.style,
            sections=draft.sections, citations=draft.citations,
            created_at=draft.created_at.isoformat(), updated_at=draft.updated_at.isoformat(),
        )
    finally:
        db.close()


@app.patch("/api/drafts/{draft_id}", response_model=DraftResponse)
def patch_draft(draft_id: str, req: DraftPatchRequest, user: User = Depends(current_user)) -> DraftResponse:
    db = SessionLocal()
    try:
        draft = db.get(PaperDraft, draft_id)
        if draft is None or draft.topic is None or draft.topic.user_id != user.id:
            raise HTTPException(status_code=404, detail="Draft not found")
        if req.style is not None:
            draft.style = req.style
        if req.sections is not None:
            bad = set(req.sections) - set(SECTION_KEYS)
            if bad:
                raise HTTPException(status_code=422, detail=f"Unknown sections: {sorted(bad)}")
            # re-render references when style switches
            if req.style is not None and "references" not in req.sections:
                journals = [j for j in draft.topic.journals if j.id in draft.citations]
                draft.sections["references"] = "\n".join(
                    format_reference(j, i + 1, req.style) for i, j in enumerate(journals))
            # reassign the JSON column so change detection fires (SQLAlchemy
            # does not track in-place mutation of JSON columns)
            draft.sections = {**draft.sections, **req.sections}
        elif req.style is not None:
            # style-only patch: re-render references (lead bug: text used to stay identical)
            journals = [j for j in draft.topic.journals if j.id in draft.citations]
            refs = "\n".join(format_reference(j, i + 1, req.style) for i, j in enumerate(journals))
            # reassign the JSON column so change detection fires
            draft.sections = {**draft.sections, "references": refs}
        db.commit()
        db.refresh(draft)
        return DraftResponse(
            id=draft.id, topic_id=draft.topic_id, style=draft.style,
            sections=draft.sections, citations=draft.citations,
            created_at=draft.created_at.isoformat(), updated_at=draft.updated_at.isoformat(),
        )
    finally:
        db.close()
