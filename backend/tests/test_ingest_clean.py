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


# --- RUN_ID=859b64a3-9031-4256-a324-fe8c5cf7fb23: halaman Pure TANPA citation_abstract ---
def _pure_page(labels: tuple[str, str]) -> str:
    """Halaman Pure tanpa citation_abstract: breadcrumb + label portal + 4 blok bersih."""
    lab_title, lab_type = labels
    paras = [
        "Tämä tutkimus esittelee uuden menetelmän hajautetun koneoppimisen "
        "optimointiin suurissa tietoaineistoissa ja mittaa sen suorituskykyä "
        "viidellä eri julkaisuaineistolla kattavasti. " * 2,
        "Tulokset osoittavat, että ehdotettu menetelmä vähentää laskennallista "
        "kuormaa merkittävästi ilman tarkkuuden menetystä verrattuna "
        "perinteisiin vertailumenetelmiin käytännön tietokannoissa. " * 2,
        "Artikkeli arvioi myös menetelmän rajoituksia ja ehdottaa jatkotutkimusta "
        "reaaliaikaisissa järjestelmissä, joissa datan jakelu ja yksityisyys "
        "nousevat keskeisiksi haasteiksi toteutuksessa. " * 2,
        "Lyhyt lisähuomio datan käsittelystä ja tallennuksesta arkistoissa.",
    ]
    body = "".join(f"<p>{t}</p>" for t in paras)
    return f"""<html lang="fi"><head><title>Pub — Portal</title>
<meta name="citation_title" content="Advanced machine learning methods">
<meta name="citation_author" content="Virtanen, Anna">
<meta name="citation_publication_date" content="2021">
</head><body>
<nav>Etusivu Julkaisut</nav>
<div class="breadcrumb">Etusivu › Tutkimus › Julkaisut</div>
<p>{lab_title}: Kehittyneet koneoppimismenetelmät</p>
<p>{lab_type}</p>
{body}
</body></html>"""


FI_LABELS = ("Julkaisun otsikon käännös",
             "Tutkimustuotos: Artikkeli › Tieteellinen › vertaisarvioitu")
EN_LABELS = ("Translation of the publication title",
             "Research output: Scientific › Article › peer reviewed")


def test_extract_strips_pure_labels_fi():
    from app.ingest import extract_main_text
    ex = extract_main_text(_pure_page(FI_LABELS))
    for bad in ("Julkaisun otsikon", "Tutkimustuotos", "vertaisarvioitu"):
        assert bad not in ex["text"], bad


def test_extract_strips_pure_labels_en():
    from app.ingest import extract_main_text
    ex = extract_main_text(_pure_page(EN_LABELS))
    for bad in ("Translation of the publication", "Research output", "peer reviewed"):
        assert bad not in ex["text"], bad


def test_fallback_body_longest_blocks_not_all():
    from app.ingest import extract_main_text, core_text, extractive_summary
    ex = extract_main_text(_pure_page(FI_LABELS))
    # 4 blok bersih -> hanya 3 terpanjang; blok pendek khusus dibuang
    assert "Lyhyt lisähuomio" not in ex["text"]
    assert "hajautetun koneoppimisen" in ex["text"]
    # summary prod-shape bersih
    s = extractive_summary(ex["text"])
    for bad in ("Julkaisun otsikon", "Tutkimustuotos", "vertaisarvioitu"):
        assert bad not in s, bad
    c = core_text(ex)
    for bad in ("Julkaisun otsikon", "Tutkimustuotos", "vertaisarvioitu"):
        assert bad not in c, bad


# --- RUN_ID=54093c80-a442-4fce-b8c2-14bbd3ebfd62: label ejaan NYATA prod (2 typo regex _PURE_LABEL)
def test_pure_label_fi_real_spelling_stripped():
    from app.ingest import _strip_pure_labels
    text = ("Tutkimustuotos: Artikkeli › Tieteellinen › vertaisarvioitu "
            "Tämä on tutkimus esittelee menetelmän.")
    cleaned = _strip_pure_labels(text)
    assert "Tutkimustuotos" not in cleaned
    assert "Artikkeli" not in cleaned and "vertaisarvioitu" not in cleaned
    assert "esittelee menetelmän" in cleaned


def test_pure_label_fi_translation_real_spelling_stripped():
    from app.ingest import _strip_pure_labels
    text = "Julkaisun otsikon käännös: Kehittyneet koneoppimismenetelmät"
    cleaned = _strip_pure_labels(text)
    assert "Julkaisun otsikon" not in cleaned
    assert "käännös" not in cleaned
    assert "Kehittyneet" in cleaned
