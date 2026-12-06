"""M8b B4: relevansi query-vs-paper, deterministik, tanpa LLM/jaringan.

Terpisah dari kredibilitas (scoring.py/credibility.py): kredibilitas = kualitas
metadata; relevansi = kecocokan dengan query. Urutan hasil = relevansi dulu
(dibanding per pita 10 poin) lalu kredibilitas.

Konsep query = token non-stopword non-generik. Tiap konsep punya varian
(singkatan -> frasa, sinonim). Paper dibuang bila konsep wajib tak tercakup
atau skor < RELEVANCE_MIN. Skor 0-100 = 60 cakupan konsep (judul 1.0, abstrak
0.8) + 25 BM25F-ringan (judul x3) + 10 frasa kontigu + 5 konteks project.
"""
from __future__ import annotations

import math
import re
from typing import Any

RELEVANCE_MIN = 40
MIN_CONCEPTS_FOR_STRICT = 2  # query >=2 konsep: wajib tercakup (lihat _required)

STOP = {"in", "of", "the", "and", "for", "a", "an", "on", "with", "to", "using",
        "use", "at", "by", "from", "is", "are", "dan", "di", "ke", "dari",
        "untuk", "yang", "dalam", "how", "what", "does", "do",
        # RUN_ID=relstop-20261206-owl: kata bantu/modal bukan konsep wajib;
        # sebelumnya 'can mathematics help...' -> n=7 konsep, _required(7)=5,
        # paper yang cakup real+world+problems saja ikut dibuang.
        "can", "cannot", "could", "should", "would", "will", "shall", "may",
        "might", "must", "help", "helps", "helped", "really", "actually",
        "truly", "make", "makes", "made", "get", "gets", "way", "ways",
        "thing", "things", "still", "also", "even", "ever", "always"}
# kata umum: boleh membantu skor (BM25) tapi bukan konsep wajib — kalau tidak,
# "Topics For Research" cocok dengan semua query berakhiran "research".
# Kata level (survey/introduction/...) diinjeksi compose_query, bukan intent user.
GENERIC = {"research", "study", "studies", "paper", "papers", "analysis",
           "review", "effect", "effects", "impact", "approach", "topic", "topics",
           "literature", "based", "new", "role", "overview", "survey",
           "introduction", "tutorial", "undergraduate", "advanced", "novel",
           "simple", "state-of-the-art", "systematic", "current", "find",
           "cs"}

# ponytail: tabel kecil. Upgrade: file per-bidang / embedding bila coverage kurang.
ABBREV: dict[str, list[str]] = {
    "ai": ["artificial intelligence"],
    "ml": ["machine learning"],
    "dl": ["deep learning"],
    "nlp": ["natural language processing"],
    "llm": ["large language model"],
    "llms": ["large language model"],
    "iot": ["internet of things"],
    "cv": ["computer vision"],
    "hci": ["human computer interaction"],
    "vr": ["virtual reality"],
    "ar": ["augmented reality"],
    "edtech": ["educational technology"],
}
SYNONYMS: dict[str, list[str]] = {
    "ai": ["ai", "artificial intelligence", "machine learning", "deep learning",
           "chatgpt", "generative ai", "large language model", "intelligent tutoring"],
    "ml": ["machine learning", "ml", "deep learning", "statistical learning"],
    "education": ["education", "educational", "school", "teaching", "teacher",
                  "pedagogy", "student", "classroom", "curriculum", "university",
                  "higher education"],
    "student": ["student", "learner", "pupil"],
    "security": ["security", "cybersecurity", "privacy", "fraud"],
    "ecommerce": ["ecommerce", "e-commerce", "online shopping", "online retail"],
    "health": ["health", "healthcare", "medical", "clinical"],
}


def _stem(t: str) -> str:
    for suf in ("ional", "ing", "es", "ed", "al", "s"):
        if t.endswith(suf) and len(t) - len(suf) >= 4:
            return t[: -len(suf)]
    return t


def tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", (text or "").lower().replace("e-commerce", "ecommerce"))


def _norm(text: str) -> str:
    return " " + " ".join(_stem(t) for t in tokens(text)) + " "


def _concepts(query: str) -> list[str]:
    seen: list[str] = []
    for t in tokens(query):
        if t in STOP or t in GENERIC or t in seen:
            continue
        seen.append(t)
    return seen


def _variants(concept: str) -> list[str]:
    vs = list(SYNONYMS.get(concept, [])) or list(ABBREV.get(concept, []))
    if concept not in vs:
        vs.insert(0, concept)
    return vs


def expand_query(query: str, context: str = "") -> dict[str, Any]:
    """Dua query (frasa + kata kunci) + konsep. Deterministik.

    frasa: query asli dengan singkatan diperluas, stopword dipertahankan.
    kata kunci: konsep (singkatan diperluas) tanpa stopword/kata umum.
    Konsep < 2 dan ada konteks -> 3 token konteks teratas ditambah ke kata kunci.
    """
    q = (query or "").strip()
    toks = tokens(q)
    phrase = " ".join(" ".join(ABBREV.get(t, [t])) for t in toks)
    concepts = _concepts(q)
    kw_parts = [" ".join(ABBREV.get(c, [c])) for c in concepts]
    if len(concepts) < 2 and context:
        extra = [t for t in _concepts(context) if t not in concepts][:3]
        kw_parts += extra
    keyword = " ".join(kw_parts)
    queries: list[str] = []
    for cand in (phrase, keyword):
        if cand and cand not in queries:
            queries.append(cand)
    return {"queries": queries or ([q] if q else []), "concepts": concepts}


def _required(n: int) -> int:
    if n <= 2:
        return n
    return math.ceil(0.6 * n)


def _count(hay: str, variant: str) -> int:
    v = _norm(variant)
    return hay.count(v) if v.strip() else 0


def score_relevance(query: str, title: str, abstract: str | None,
                    context: str = "", idf: dict[str, float] | None = None
                    ) -> dict[str, Any]:
    """-> {score 0-100, matched_terms, covered, required, passes}. Tanpa konsep -> lolos 100."""
    concepts = _concepts(query)
    if not concepts:
        return {"score": 100, "matched_terms": [], "covered": 0, "required": 0, "passes": True}
    t_h, a_h = _norm(title), _norm(abstract or "")
    cover = 0.0
    covered = 0
    matched: list[str] = []
    bm_num = bm_den = 0.0
    for c in concepts:
        tf_t = tf_a = 0
        hit = None
        for v in _variants(c):
            ct, ca = _count(t_h, v), _count(a_h, v)
            if (ct or ca) and hit is None:
                hit = v
            tf_t += ct
            tf_a += ca
        w = (idf or {}).get(c, 1.0)
        tf = 3 * tf_t + tf_a
        bm_num += w * (tf * 2.2 / (tf + 1.2)) / 2.2
        bm_den += w
        if tf_t:
            cover += 1.0
        elif tf_a:
            cover += 0.8
        if tf_t or tf_a:
            covered += 1
            matched.append(hit or c)
    n = len(concepts)
    # frasa kontigu: token query berurutan (singkatan diperluas) di judul/abstrak
    exp = expand_query(query)["queries"]
    phrase_hit = any(_norm(re.sub(r"\b(" + "|".join(STOP) + r")\b", " ", p)).strip()
                     and _norm(re.sub(r"\b(" + "|".join(STOP) + r")\b", " ", p)) in (t_h + a_h)
                     for p in exp)
    ctx = _concepts(context)
    ctx_hit = bool(ctx) and sum(1 for c in ctx if _count(t_h + a_h, c)) / len(ctx) >= 0.3
    score = round(60 * cover / n + 25 * bm_num / bm_den + (10 if phrase_hit else 0)
                  + (5 if ctx_hit else 0))
    score = max(0, min(100, score))
    req = _required(n)
    return {"score": score, "matched_terms": matched, "covered": covered,
            "required": req, "passes": covered >= req and score >= RELEVANCE_MIN}


def _idf(query: str, papers: list[Any]) -> dict[str, float]:
    n = len(papers)
    out: dict[str, float] = {}
    for c in _concepts(query):
        df = sum(1 for p in papers
                 if any(_count(_norm((p.title or "") + " " + (p.abstract or "")), v)
                        for v in _variants(c)))
        out[c] = math.log(1 + (n - df + 0.5) / (df + 0.5))
    return out


def rerank(papers: list[Any], query: str, context: str = "",
           credibility_of=None) -> tuple[list[Any], list[dict[str, Any]]]:
    """-> (kept urut relevansi->kredibilitas, dropped[{title,relevance,reason}]).

    Paper diberi atribut relevance + matched_terms (model_copy). credibility_of(p)->int
    opsional; tanpa itu urutan kedua = jumlah sitasi.
    """
    idf = _idf(query, papers)
    kept: list[tuple[tuple, Any]] = []
    dropped: list[dict[str, Any]] = []
    scores = [score_relevance(query, p.title or "", p.abstract, context, idf)
              for p in papers]
    # M8b: kalau TIDAK ada satu pun paper mencocokkan konsep (reranker buta —
    # fixture minim metadata / sumber tanpa abstrak), jangan buang semua:
    # kembalikan apa adanya dengan skor rendah (degradasi > kehampaan palsu).
    # Bila ada paper yang cocok, ambang ketat berlaku (inti B4).
    no_signal = not any(s["covered"] > 0 for s in scores) or not idf
    for p, r in zip(papers, scores):
        passes = r["passes"] or no_signal
        p2 = p.model_copy(update={"relevance": r["score"], "matched_terms": r["matched_terms"]})
        if not passes:
            dropped.append({"title": p.title, "relevance": r["score"],
                            "reason": f"covers {r['covered']}/{r['required']} required concepts"
                            if r["covered"] < r["required"] else "below relevance threshold"})
            continue
        cred = credibility_of(p) if credibility_of else (p.citation_count or 0)
        kept.append(((r["score"] // 10, cred, r["score"]), p2))
    kept.sort(key=lambda x: x[0], reverse=True)
    return [p for _, p in kept], dropped
