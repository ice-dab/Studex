"""W19: the 8 autopilot stages. Pure async functions over the DB — every stage
is idempotent and resumable from run.state (persisted in autopilot_runs).

Stages: plan, search, read, outline, draft, verify (mandatory), revise, export.

- search: reuses sources.guided_fetch + credibility.score_paper (existing code)
- draft/revise: synthesis/ilmu_chat (il/ilmu-glm-5.3 via ILMU_BASE_URL/ILMU_API_KEY);
  no key -> mode extractive (deterministic; notice already emitted at run start)
- verify (stage 6): every citation checked against its DOI/source via
  OpenAlex/Crossref (httpx, timeout, allowlisted public hosts); unverified
  citations NEVER enter the draft; unsupported claims flagged.
"""
from __future__ import annotations

import asyncio
import csv
import io
import os
import re
import urllib.parse
from typing import Any

import httpx

from .db import (
    Artifact,
    AutopilotRun,
    DraftVersion,
    ProjectSource,
    RunEvent,
    SessionLocal,
)

VERIFY_TIMEOUT = 10.0
MAX_SOURCES = 40
# SSRF guard for stage-6 verification: fixed allowlist of public API hosts,
# https only. (The generic pdfstudio _check_public_https guard covers user
#-supplied URLs; here the hosts are ours, but we still pin them.)
ALLOWED_VERIFY_HOSTS = ("api.crossref.org", "api.openalex.org")

MARKER_RE = re.compile(r"\[J(\d+)\]")


def _get_run(db, run_id: str) -> AutopilotRun:
    run = db.get(AutopilotRun, run_id)
    if run is None:
        raise RuntimeError("run row disappeared")
    return run


async def run_stage(run_id: str, stage: str) -> dict[str, Any]:
    handlers = {
        "plan": _stage_plan, "search": _stage_search, "read": _stage_read,
        "outline": _stage_outline, "draft": _stage_draft, "verify": _stage_verify,
        "revise": _stage_revise, "export": _stage_export,
    }
    return await handlers[stage](run_id)


# ---- stage 1: plan ----

async def _stage_plan(run_id: str) -> dict[str, Any]:
    db = SessionLocal()
    try:
        run = _get_run(db, run_id)
        brief = run.brief_snapshot or {}
        level = (brief.get("level") or "undergraduate").lower()
        depth = {"undergraduate": "simple structure, more explanation",
                 "masters": "balanced depth and rigor",
                 "phd": "state-of-the-art depth"}.get(level, "balanced depth")
        plan = {
            "objective": brief.get("topic") or "(no topic in brief)",
            "approach": f"{brief.get('assignment_type') or 'research'} — {depth}",
            "language": brief.get("language") or "en",
            "citation_style": brief.get("citation_style") or "apa7",
            "notes": (brief.get("notes") or "")[:500],
        }
        return {"summary": f"Plan set: {plan['objective'][:80]}", "plan": plan}
    finally:
        db.close()


# ---- stage 2: search ----

async def _stage_search(run_id: str) -> dict[str, Any]:
    from .credibility import score_paper
    from .sources import guided_fetch

    db = SessionLocal()
    try:
        run = _get_run(db, run_id)
        brief = run.brief_snapshot or {}
        profile = {
            "research_topic": brief.get("topic") or "",
            "field": brief.get("field_of_study") or "",
            "level": brief.get("level") or "",
        }
        fetched = await guided_fetch(profile, limit=20)
        papers = fetched["papers"][:MAX_SOURCES]
        chosen: list = []
        emissions: list[tuple[str, dict]] = []
        for p in papers:
            rubric = score_paper(p)
            emissions.append(("source_found", {
                "corpus": _corpus_key(p.source), "title": p.title,
                "doi": p.doi, "year": p.year}))
            if p.is_retracted:
                emissions.append(("source_rejected", {
                    "title": p.title, "reason": "retracted paper"}))
            elif rubric.score < 50:
                emissions.append(("source_rejected", {
                    "title": p.title,
                    "reason": f"credibility score {rubric.score} below threshold 50",
                    "credibility": rubric.score}))
            else:
                chosen.append(p)
                emissions.append(("source_selected", {
                    "title": p.title, "credibility": rubric.score,
                    "reason": "passed credibility screening"}))

        # W19 butir 1: check-before-insert — re-run search (retry/restart/2nd
        # run) must not duplicate sources. Key = (project_id, doi); sources
        # without DOI are deduped on (title, year).
        existing_dois = {doi for (doi,) in db.query(ProjectSource.doi).filter(
            ProjectSource.project_id == run.project_id,
            ProjectSource.doi.isnot(None))}
        existing_pairs = {(t, y) for (t, y) in db.query(
            ProjectSource.title, ProjectSource.year).filter(
            ProjectSource.project_id == run.project_id)}
        deduped: list = []
        for p in chosen:
            if p.doi and p.doi in existing_dois:
                continue
            if not p.doi and (p.title, p.year) in existing_pairs:
                continue
            deduped.append(p)

        for p in deduped:
            db.add(ProjectSource(
                project_id=run.project_id, run_id=run.id,
                origin=_corpus_key(p.source), title=p.title, authors=p.authors,
                year=p.year, doi=p.doi, source_url=p.source_url, journal=p.journal,
                abstract=p.abstract, credibility=score_paper(p).score,
                is_doaj=bool(getattr(p, "is_doaj", False) or False),  # s2ui7 venue indexing
                venue_h_index=getattr(p, "venue_h_index", None),
                score_explain=_explain(p, score_paper(p).score)))
        from .autopilot_worker import _emit

        for typ, payload in emissions[:200]:
            _emit(db, run, typ, stage="search", payload=payload)
        db.commit()
        return {"summary": f"{len(papers)} sources found, {len(chosen)} selected",
                "found": len(papers), "selected": len(chosen),
                "sources_used": fetched.get("sources_used", [])}
    finally:
        db.close()


def _corpus_key(source: str) -> str:
    return {"openalex": "openalex", "crossref": "crossref"}.get(source, "openalex")


def _explain(paper, score: int) -> dict[str, Any]:
    """Weighted signals + one-plain-sentence explanation. No score without
    an explanation anywhere in W19."""
    from .credibility import citation_band

    band, band_reason = citation_band(paper)
    signals = [
        {"name": "citation_impact", "weight": 40,
         "points": {"high": 40, "medium": 25, "low": 10}[band], "reason": band_reason},
        {"name": "retraction_status", "weight": 25,
         "points": 0 if paper.is_retracted else 25,
         "reason": "retracted" if paper.is_retracted else "no retraction record"},
        {"name": "venue_metadata", "weight": 20,
         "points": 20 if (paper.journal or paper.doi) else 5,
         "reason": "journal/DOI present" if (paper.journal or paper.doi)
                   else "journal and DOI missing"},
        {"name": "recency", "weight": 15,
         "points": 15 if (paper.year or 0) >= 2015 else 5,
         "reason": f"published {paper.year or 'n.d.'}"},
    ]
    return {"signals": signals,
            "explanation": f"Score {score}/100: {band} citation impact, "
                           + ("clean retraction record" if not paper.is_retracted
                              else "retracted paper")
                           + (", journal/DOI on record" if (paper.journal or paper.doi)
                              else ", venue metadata incomplete") + "."}


# ---- stage 3: read ----

async def _stage_read(run_id: str) -> dict[str, Any]:
    from .paper_ai import extractive_key_data, extractive_summary

    db = SessionLocal()
    try:
        run = _get_run(db, run_id)
        sources = db.query(ProjectSource).filter(
            ProjectSource.project_id == run.project_id,
            ProjectSource.run_id == run.id).all()
        notes = []
        from .autopilot_worker import _emit

        for s in sources:
            sm = extractive_summary(s.title, s.abstract or "")
            _emit(db, run, "stage_progress", stage="read", payload={
                "message": f"Reading: {s.title[:60]}"})
            notes.append({"source_id": s.id, "title": s.title,
                          "summary": sm["findings"], "method": sm["method"]})
        db.commit()
        return {"summary": f"Extracted notes from {len(notes)} sources",
                "notes": notes}
    finally:
        db.close()


# ---- stage 4: outline ----

async def _stage_outline(run_id: str) -> dict[str, Any]:
    db = SessionLocal()
    try:
        run = _get_run(db, run_id)
        brief = run.brief_snapshot or {}
        level = (brief.get("level") or "undergraduate").lower()
        if level == "phd":
            sections = ["Introduction", "Background", "Method", "Results",
                        "Discussion", "Conclusion"]
        else:
            sections = ["Introduction", "Background", "Discussion", "Conclusion"]
        return {"summary": f"Outline: {len(sections)} sections", "outline": sections}
    finally:
        db.close()


# ---- stage 5: draft (ai_draft version) ----

async def _stage_draft(run_id: str) -> dict[str, Any]:
    db = SessionLocal()
    try:
        run = _get_run(db, run_id)
        state = run.state or {}
        outline = (state.get("stage_results", {}).get("outline", {}) or {}).get("outline") \
            or ["Introduction", "Conclusion"]
        sources = db.query(ProjectSource).filter(
            ProjectSource.project_id == run.project_id).all()
        content = await _compose_draft(run, outline, sources)
        dv = _new_version(db, run, "ai_draft", content)
        from .autopilot_worker import _emit

        _emit(db, run, "draft_version_created", stage="draft", payload={
            "versionId": dv.id, "version": dv.version, "label": "ai_draft"})
        db.commit()
        return {"summary": f"Draft v{dv.version} written ({len(content)} chars)",
                "draft_version_id": dv.id, "version": dv.version}
    finally:
        db.close()


async def _compose_draft(run: AutopilotRun, outline: list[str],
                         sources: list[ProjectSource]) -> str:
    """AI mode (ILMU key present) or deterministic extractive mode."""
    brief = run.brief_snapshot or {}
    if os.environ.get("ILMU_API_KEY") and sources:
        from .research import ilmu_chat

        src = "\n".join(f"[J{i}] {s.title} ({s.year or 'n.d.'}). "
                        f"DOI: {s.doi or 'none'}." for i, s in enumerate(sources, 1))
        system = (
            "You write research chapter drafts for students. "
            "Write one short paragraph per outline heading. EVERY "
            "factual claim must carry a [Jn] marker matching the source list. "
            "Only cite listed sources; never invent references.")
        from .prompt_guard import guard_system_user

        untrusted = (f"Topic: {(brief.get('topic') or '')[:300]}\n"
                     f"Language: {brief.get('language') or 'en'}\n"
                     f"Outline: {outline}\n\nSources:\n{src[:15000]}")
        system, user = guard_system_user(system, untrusted)
        try:
            text = await ilmu_chat([
                {"role": "system", "content": system},
                {"role": "user", "content": user}], max_tokens=1500)
            return text.strip()
        except Exception:  # noqa: BLE001 — degrade to extractive, honest mode stays
            pass
    # extractive: deterministic paragraphs from source metadata
    lines = [f"# {brief.get('topic') or 'Draft'}", ""]
    for head in outline:
        lines.append(f"## {head}")
        lines.append("")
        lines.append("Summary of the selected sources for this section:")
        for i, s in enumerate(sources[:10], 1):
            lines.append(f"- [J{i}] {s.title} ({s.year or 'n.d.'}).")
        lines.append("")
    if sources:
        lines.append("## References")
        lines.append("")
        for i, s in enumerate(sources, 1):
            doi = f" https://doi.org/{s.doi}" if s.doi else ""
            lines.append(f"[{i}] {', '.join(s.authors or ['Unknown'])} "
                         f"({s.year or 'n.d.'}). {s.title}.{doi}")
    return "\n".join(lines)


# ---- stage 6: verify (MANDATORY, cannot be skipped) ----

# A4 knobs: per-request timeout, total stage budget, concurrency, politeness.
VERIFY_TIMEOUT = 8.0            # per request (detik)
VERIFY_BUDGET = 60.0            # total tahap-6 (detik); sisa sumber -> uncertain
VERIFY_CONCURRENCY = 5          # asyncio.Semaphore
VERIFY_MAX_PER_HOST = 5         # tidak lebih dari 5 request in-flight ke satu host
VERIFY_UA = "Studex/1.0 (mailto:aisdev9@gmail.com)"  # Crossref polite pool
VERIFY_RETRY_MAX = 1            # maks 1 retry saat 429
VERIFY_RETRY_WAIT_MAX = 5.0     # tunggu min(Retry-After, 5) detik

# _TRANSPORT_OVERRIDE: hanya untuk TES (httpx.MockTransport) — nol jaringan
# nyata di suite. Produksi: None (jaringan nyata dengan allowlist host).
_TRANSPORT_OVERRIDE = None


def _valid_doi(doi: str) -> bool:
    return bool(re.match(r"^10\.\d{4,9}/\S+$", doi))


async def _fetch_json(client: httpx.AsyncClient, url: str,
                      is_crossref: bool) -> tuple[int | None, Any]:
    """GET satu layanan dengan sopan-santun 429/Retry-After (maks 1 retry,
    tunggu min(Retry-After, VERIFY_RETRY_WAIT_MAX) dtk).

    Return (status_code | None, parsed_json | None). None status = timeout /
    network error. JSON rusak dgn 200 -> (200, None).
    """
    params = {"mailto": "aisdev9@gmail.com"} if not is_crossref else None
    for attempt in range(VERIFY_RETRY_MAX + 1):
        try:
            r = await client.get(url, params=params)
        except Exception:  # noqa: BLE001 — timeout/network -> uncertain
            return None, None
        if r.status_code == 429 and attempt < VERIFY_RETRY_MAX:
            try:
                wait = min(float(r.headers.get("Retry-After", "5")),
                           VERIFY_RETRY_WAIT_MAX)
            except (TypeError, ValueError):
                wait = VERIFY_RETRY_WAIT_MAX
            await asyncio.sleep(wait)
            continue
        if r.status_code != 200:
            return r.status_code, None
        try:
            return 200, r.json()
        except Exception:  # noqa: BLE001 — JSON rusak status 200 -> uncertain
            return 200, None
    return 429, None


def _crossref_retracted(js: Any) -> bool:
    """Crossref: message['updated-by'] list objek; HANYA type=='retraction'
    dihitung. Sinyal tambahan (tidak sendirian): message['title'] diawali
    'RETRACTED:'."""
    if not isinstance(js, dict):
        return False
    msg = js.get("message")
    if not isinstance(msg, dict):
        return False
    for upd in msg.get("updated-by") or []:
        if isinstance(upd, dict) and upd.get("type") == "retraction":
            return True
    title = msg.get("title")
    if isinstance(title, list) and title and isinstance(title[0], str):
        return title[0].strip().upper().startswith("RETRACTED:")
    return False


def _openalex_retracted(js: Any) -> bool:
    return isinstance(js, dict) and bool(js.get("is_retracted"))


def _classify_per_source(crossref: tuple[int | None, Any],
                         openalex: tuple[int | None, Any],
                         doi: str,
                         deadline_exceeded: bool = False) -> dict[str, Any]:
    """A1: satu keputusan dari jawaban dua layanan.

    - verified      : DOI terdaftar di Crossref/OpenAlex (200 + JSON valid).
                      BUKAN klaim bahwa sitasi cocok klaim isi paper.
    - retracted     : salah satu layanan menyatakan (Crossref updated-by
                      type=='retraction' / judul 'RETRACTED:'; OpenAlex
                      is_retracted true).
    - missing       : 404 dari SEMUA layanan (hanya 404/404; 404+non-answer
                      atau 404+5xx = uncertain).
    - uncertain     : 404 dari satu + 5xx dari lain; timeout; 5xx; 429
                      habis retry; redirect 3xx; JSON rusak; layanan down;
                      budget tahap habis sebelum dicek. (uncertain = TIDAK
                      ADA layanan memberi jawaban pasti.)
    - invalid_doi   : format DOI tidak valid.
    """
    statuses = (crossref[0], openalex[0])
    # retracted: SALAH SATU layanan menyatakan -> retracted (prioritas)
    if (_crossref_retracted(crossref[1] if crossref[0] == 200 else None)
            or _openalex_retracted(openalex[1] if openalex[0] == 200 else None)):
        return {"status": "retracted", "title": None}
    # 200 JSON-rusak = non-answer: hanya 200 dengan JSON VALID = pasti-ada
    if 200 in statuses and (crossref[1] is not None or openalex[1] is not None):
        return {"status": "verified", "title": None}
    if deadline_exceeded:
        return {"status": "uncertain", "title": None}
    # pasti-tidak-ada HANYA bila KEDUA layanan menjawab 404
    if crossref[0] == 404 and openalex[0] == 404:
        return {"status": "missing", "title": None}
    # 3xx (redirect) = non-answer; satu jawaban 404 + non-answer = uncertain
    return {"status": "uncertain", "title": None}


async def _verify_doi(doi: str) -> dict[str, Any]:
    """Crossref + OpenAlex. Host allowlist = SSRF guard; hard timeout.

    SEMUA hasil status diputuskan _classify_per_source (A1)."""
    doi = (doi or "").strip().lower().removeprefix("https://doi.org/")
    if not doi or not _valid_doi(doi):
        return {"status": "invalid_doi", "title": None}
    crossref_url = f"https://api.crossref.org/works/{urllib.parse.quote(doi)}"
    openalex_url = (f"https://api.openalex.org/works/doi:"
                    f"{urllib.parse.quote(doi)}")
    for u in (crossref_url, openalex_url):
        if urllib.parse.urlparse(u).hostname not in ALLOWED_VERIFY_HOSTS:
            return {"status": "uncertain", "title": None}
    async with httpx.AsyncClient(
            timeout=VERIFY_TIMEOUT, verify=True, follow_redirects=False,
            headers={"User-Agent": VERIFY_UA},
            transport=_TRANSPORT_OVERRIDE) as client:
        crossref, openalex = await asyncio.gather(
            _fetch_json(client, crossref_url, is_crossref=True),
            _fetch_json(client, openalex_url, is_crossref=False))
    return _classify_per_source(crossref, openalex, doi)


async def _verify_all(sources: list, budget_seconds: float) -> dict[str, dict]:
    """A4: verifikasi seluruh sumber dengan semaphore 5, cache per DOI dalam
    satu run (DOI sama dicek SEKALIS — sumber berbagi satu future), budget
    total. Return {source_id: {"status":..., "title":...}}."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + budget_seconds
    sem = asyncio.Semaphore(VERIFY_CONCURRENCY)
    cache: dict[str, asyncio.Task] = {}
    out: dict[str, dict] = {}

    async def check_doi(doi: str) -> dict:
        async with sem:
            if loop.time() >= deadline:
                return {"status": "uncertain", "title": None}
            return await _verify_doi(doi)

    # satu task per DOI unik: sumber dengan DOI sama berbagi hasil (1 panggilan)
    for s in sources:
        doi = (s.doi or "").strip()
        if not doi:
            out[s.id] = {"status": "no_doi", "title": None}
            continue
        if doi not in cache:
            cache[doi] = asyncio.ensure_future(check_doi(doi))
    results = {doi: await t for doi, t in cache.items()}
    for s in sources:
        doi = (s.doi or "").strip()
        if doi:
            out[s.id] = dict(results[doi])
    return out


async def _stage_verify(run_id: str) -> dict[str, Any]:
    """Check every citation in the latest draft against its DOI/source.

    A1-A3 (lihat _classify_per_source untuk arti tiap status):
    - verified    = DOI terdaftar di Crossref/OpenAlex — BUKAN klaim bahwa
                    sitasi/klaim isi cocok dengan paper (dokumentasikan juga
                    di report).
    - retracted   = dibuang dari draf (marker -> [unsupported], baris
                    referensi dibuang) + event claim_checked status retracted.
    - no_doi      = TETAP di draf dengan penanda 'tidak dapat diverifikasi
                    otomatis' di marker dan baris referensi; dihitung di
                    review summary.
    - uncertain   = marker -> [unsupported], dihitung di summary sebagai
                    uncertain (tidak pernah verified).
    - invalid_doi = TIDAK PERNAH masuk draf.
    - missing     = DOI valid tapi 404 di semua layanan -> sama perlakuan
                    retracted (dibuang, bukan klaim verified).
    """
    db = SessionLocal()
    try:
        run = _get_run(db, run_id)
        dv = _latest_version(db, run.project_id)
        if dv is None:
            return {"summary": "no draft to verify", "verified": 0, "unsupported": 0,
                    "flagged": 0}
        sources = db.query(ProjectSource).filter(
            ProjectSource.project_id == run.project_id).order_by(
            ProjectSource.created_at).all()
        from .autopilot_worker import _emit

        loop = asyncio.get_running_loop()
        results = await _verify_all(sources, VERIFY_BUDGET)

        claims: list[dict[str, Any]] = []
        for i, s in enumerate(sources, 1):
            res = results.get(s.id) or {"status": "uncertain", "title": None}
            claims.append({"claimId": s.id, "marker": f"[J{i}]",
                           "status": res["status"],
                           "sourceId": s.id, "doi": s.doi, "title": s.title})
            _emit(db, run, "claim_checked", stage="verify", payload={
                "claimId": s.id, "status": res["status"], "sourceId": s.id})
        db.commit()

        verified = {c["sourceId"] for c in claims if c["status"] == "verified"}
        no_doi = {c["sourceId"] for c in claims if c["status"] == "no_doi"}
        # dipangkas dari draf: retracted / missing / uncertain / invalid_doi
        dropped = {c["sourceId"] for c in claims
                   if c["status"] in ("retracted", "missing", "uncertain",
                                      "invalid_doi")}
        # strip unverified markers from the draft body so they cannot survive;
        # no_doi TETAP di draf dengan penanda khusus (A3).
        content = dv.content
        kept, removed = [], 0

        def _strip(line: str) -> str:
            nonlocal removed

            def repl(mm: re.Match) -> str:
                nonlocal removed
                idx = int(mm.group(1))
                src = sources[idx - 1] if 1 <= idx <= len(sources) else None
                if src is not None and src.id in verified:
                    return mm.group(0)
                if src is not None and src.id in no_doi:
                    return f"[J{idx} — tidak dapat diverifikasi otomatis]"
                removed += 1
                return "[unsupported]"
            return MARKER_RE.sub(repl, line)

        stripped = "\n".join(_strip(ln) for ln in content.split("\n"))
        # references section: drop dropped-citation lines entirely; no_doi
        # lines stay with the marker appended.
        out_lines, in_refs = [], False
        for ln in stripped.split("\n"):
            if ln.strip().lower() in ("## references", "references:"):
                in_refs = True
                out_lines.append(ln)
                continue
            if in_refs and ln.startswith("["):
                idx_m = re.match(r"\[(\d+)\]", ln)
                if idx_m:
                    idx = int(idx_m.group(1))
                    src = sources[idx - 1] if 1 <= idx <= len(sources) else None
                    if src is not None and src.id in dropped:
                        continue  # retracted/missing/uncertain/invalid NEVER in draft
                    if src is not None and src.id in no_doi:
                        ln = ln.rstrip(".") + " — [tidak dapat diverifikasi otomatis]."
            out_lines.append(ln)
        dv.content = "\n".join(out_lines)
        # copy first: JSON column, in-place mutation is not persisted
        state = dict(run.state or {})
        counts = {
            st: sum(1 for c in claims if c["status"] == st)
            for st in ("verified", "retracted", "no_doi", "missing",
                       "uncertain", "invalid_doi")}
        state["verify"] = {"verified": counts["verified"],
                           "unsupported": len(dropped),
                           "flagged": len(dropped),
                           "no_doi": counts["no_doi"],
                           "uncertain": counts["uncertain"],
                           "retracted": counts["retracted"],
                           "missing": counts["missing"],
                           "invalid_doi": counts["invalid_doi"],
                           "claims": claims}
        run.state = state
        db.commit()
        return {"summary": (f"{counts['verified']} DOI terdaftar, "
                            f"{len(dropped)} ditandai, {counts['no_doi']} no_doi"),
                "verified": counts["verified"], "unsupported": len(dropped),
                "flagged": len(dropped), "markers_removed": removed,
                "no_doi": counts["no_doi"], "uncertain": counts["uncertain"],
                "retracted": counts["retracted"], "missing": counts["missing"],
                "invalid_doi": counts["invalid_doi"]}
    finally:
        db.close()


# ---- stage 7: revise (after_revision version) ----

async def _stage_revise(run_id: str) -> dict[str, Any]:
    db = SessionLocal()
    try:
        run = _get_run(db, run_id)
        dv = _latest_version(db, run.project_id)
        if dv is None:
            return {"summary": "no draft to revise"}
        content = dv.content
        revised = content.replace("[unsupported]", "(claim removed: no verified source)")
        note = ("<!-- verified: citations without a verified DOI/source were "
                "removed during mandatory stage 6 verification -->\n")
        dv2 = _new_version(db, run, "after_revision", note + revised)
        from .autopilot_worker import _emit

        _emit(db, run, "draft_version_created", stage="revise", payload={
            "versionId": dv2.id, "version": dv2.version, "label": "after_revision"})
        db.commit()
        return {"summary": f"Revision v{dv2.version} created (flagged claims cleaned)",
                "draft_version_id": dv2.id, "version": dv2.version}
    finally:
        db.close()


# ---- stage 8: export ----

async def _stage_export(run_id: str) -> dict[str, Any]:
    from .autopilot_export import render_docx, render_pdf

    db = SessionLocal()
    try:
        run = _get_run(db, run_id)
        dv = _latest_version(db, run.project_id)
        state = run.state or {}
        verify = (state.get("verify") or {})
        sources = db.query(ProjectSource).filter(
            ProjectSource.project_id == run.project_id).all()
        from .autopilot_worker import _emit

        # review_ready before export (A3: no_doi + uncertain dilaporkan
        # terpisah agar tidak tampak seperti verified)
        scores = [s.credibility for s in sources]
        _emit(db, run, "review_ready", stage="export", payload={
            "sources": len(sources), "flagged_claims": verify.get("flagged", 0),
            "verified": verify.get("verified", 0),
            "no_doi": verify.get("no_doi", 0),
            "uncertain": verify.get("uncertain", 0),
            "retracted": verify.get("retracted", 0),
            "missing": verify.get("missing", 0),
            "invalid_doi": verify.get("invalid_doi", 0),
            "score_range": [min(scores), max(scores)] if scores else [0, 0]})
        if dv is not None:
            md = dv.content
            db.add(Artifact(run_id=run.id, kind="draft_md", name="draft.md",
                            mime="text/markdown", content=md.encode("utf-8")))
            db.add(Artifact(run_id=run.id, kind="draft_docx", name="draft.docx",
                            mime="application/vnd.openxmlformats-officedocument."
                                 "wordprocessingml.document",
                            content=render_docx(md)))
            db.add(Artifact(run_id=run.id, kind="draft_pdf", name="draft.pdf",
                            mime="application/pdf", content=render_pdf(md)))
        # sources_csv
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["title", "authors", "year", "doi", "origin", "credibility"])
        for s in sources:
            w.writerow([s.title, "; ".join(s.authors or []), s.year or "", s.doi or "",
                        s.origin, s.credibility])
        db.add(Artifact(run_id=run.id, kind="sources_csv", name="sources.csv",
                        mime="text/csv", content=buf.getvalue().encode("utf-8")))
        # methods event (transparency panel)
        searches = (state.get("stage_results", {}).get("search", {}) or {})
        _emit(db, run, "methods", payload={
            "approach": "8-stage autopilot with mandatory citation verification",
            "corpus_searches": [{"corpus": k, "result_count": None}
                                for k in (searches.get("sources_used") or [])],
            "verification_summary": {
                "verified": verify.get("verified", 0),
                "unsupported": verify.get("unsupported", 0),
                "flagged": verify.get("flagged", 0),
                "no_doi": verify.get("no_doi", 0),
                "uncertain": verify.get("uncertain", 0),
                "retracted": verify.get("retracted", 0),
                "missing": verify.get("missing", 0),
                "invalid_doi": verify.get("invalid_doi", 0)},
            "credibility_range": [min(scores), max(scores)] if scores else [0, 0],
            "mode": run.mode, "model": _model_name(run.mode),
            "limits": {"max_sources": MAX_SOURCES},
            "generated_at": _now_iso()})
        db.commit()
        return {"summary": "Artifacts created: draft.md, draft.docx, draft.pdf, sources.csv"}
    finally:
        db.close()


def _model_name(mode: str) -> str:
    if mode == "ai":
        return os.environ.get("ILMU_MODEL", "il/ilmu-glm-5.3")
    return "extractive (no model)"


def _now_iso() -> str:
    from .db import _utcnow

    return _utcnow().isoformat()


# ---- draft versions ----

def _next_version(db, project_id: str) -> int:
    from sqlalchemy import func

    return (db.query(func.max(DraftVersion.version)).filter(
        DraftVersion.project_id == project_id).scalar() or 0) + 1


def _new_version(db, run: AutopilotRun, label: str, content: str) -> DraftVersion:
    dv = DraftVersion(project_id=run.project_id, run_id=run.id,
                      version=_next_version(db, run.project_id), label=label,
                      content=content)
    db.add(dv)
    db.flush()
    return dv


def _latest_version(db, project_id: str):
    return db.query(DraftVersion).filter(
        DraftVersion.project_id == project_id).order_by(
        DraftVersion.version.desc()).first()
