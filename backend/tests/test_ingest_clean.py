# RUN_ID=4d6d3b5a-bda9-4501-8315-af75291e53a1
"""B8/B7 fix: ekstraksi bersih (meta citation_*) + terjemah hanya inti."""
import asyncio

ABSTRACT = ("Tutkimus esittelee liiketoimintatiedon kuution, joka jäsentää "
            "organisaation tietotarpeet kolmeen ulottuvuuteen. Malli auttaa "
            "johtajia ymmärtämään, millaista tietoa päätöksenteko vaatii. "
            + "Lisäksi artikkeli vertailee aiempia luokituksia ja ehdottaa jatkotutkimusta. " * 30)
PAGE = f"""<html lang="fi"><head><title>A cube of business information — TUNI</title>
<meta name="citation_title" content="A cube of business information">
<meta name="citation_author" content="Ahonen, Jussi">
<meta name="citation_author" content="Virtanen, Liisa">
<meta name="citation_publication_date" content="2005">
<meta name="citation_abstract" content="{ABSTRACT}">
</head><body>
<nav>Etusivu Julkaisut</nav>
<div class="breadcrumb">Julkaisun otsikon käännös</div>
<p>Tutkimustuotos: Artikkeli › Tieteellinen › vertaisarvioitu, tekstiä tekstiä tekstiä tekstiä.</p>
<div class="bibtex"><pre>@article{{x, note = "Ulrich's: refereed", year = "2005", volume = "12"}}</pre>
<p>BibTeX note = "Contribution to journal" volume = "12" language = "English" ok</p></div>
</body></html>"""


def test_extract_prefers_meta_and_drops_bibtex():
    from app.ingest import extract_main_text
    ex = extract_main_text(PAGE)
    assert ex["title"] == "A cube of business information"
    assert ex["authors"] == ["Ahonen, Jussi", "Virtanen, Liisa"]
    assert ex["abstract"].startswith("Tutkimus esittelee")
    for bad in ("BibTeX", "note =", "volume =", "Julkaisun otsikon", "Tutkimustuotos"):
        assert bad not in ex["text"]


def test_ingest_translates_only_core(monkeypatch):
    from app import ingest, langdetect
    calls = []

    async def fake_translate(text, target):
        calls.append(text)
        return "EN: " + text[:50]

    async def fake_fetch(url):
        return PAGE
    monkeypatch.setenv("ILMU_API_KEY", "x")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "ilmu")
    monkeypatch.setattr(langdetect, "_ilmu_translate", fake_translate)
    monkeypatch.setattr(ingest, "_fetch_html", fake_fetch)
    monkeypatch.setattr(ingest, "_cache", {})
    out = asyncio.run(ingest.ingest_url("https://example.com/p"))
    assert out["ok"]
    s = out["summary"]
    assert "A cube of business information" in s and "Ahonen" in s
    assert "Tutkimus esittelee" in s
    for bad in ("BibTeX", "note =", "volume ="):
        assert bad not in s
    assert len(calls) == 1 and len(calls[0]) <= 1200
    assert calls[0].startswith("A cube of business information")
    assert out["translated"]["mode"] == "llm"


def test_translate_timeout_proportional(monkeypatch):
    from app import langdetect
    seen = {}

    async def fake_wait_for(coro, timeout):
        seen["t"] = timeout
        coro.close()
        return "ok"
    monkeypatch.setenv("ILMU_API_KEY", "x")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "ilmu")
    monkeypatch.setattr(langdetect.asyncio, "wait_for", fake_wait_for)
    langdetect.translate_text("Tämä on suomea. " * 75, "en")  # 1200 char
    assert seen["t"] == 11.0
    langdetect.translate_text("Tämä on suomea. " * 1000, "en")
    assert seen["t"] == 25.0
