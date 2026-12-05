# RUN_ID=da9da967-b97f-413a-902a-fe1fb0ffcef3
"""QA-013 (r2): note jujur saat fetch PDF gagal.

Upstream 404 -> note HARUS menyebut alasan fetch gagal (bukan menyesatkan
'No direct PDF link available' — paper PUNYA link PDF, fetch-nya yang gagal).
Stub best-effort tetap (201 kind=txt).
QA-015 (r2): signup email duplikat -> respons netral generik (tidak
menyebut email terdaftar); login tidak diubah.
"""
from __future__ import annotations

import pytest


# ---------- QA-013 ----------

def test_qa013_fetch_404_honest_note(client, monkeypatch):
    h = signup(client)
    tid, journals = _make_topic_with_journals(client, h, monkeypatch, included=1)
    paper = [j for j in journals if j["prisma_stage"] == "included"][0]

    import app.pdfstudio as pdf_mod

    def http_404(url):
        raise pdf_mod.httpx.HTTPStatusError(
            "404 Not Found",
            request=pdf_mod.httpx.Request("GET", url),
            response=pdf_mod.httpx.Response(404, request=pdf_mod.httpx.Request("GET", url)),
        )

    monkeypatch.setattr(pdf_mod, "_fetch_paper_pdf", http_404)
    r = client.post("/api/files/save-paper", json={"paper_id": paper["id"]}, headers=h)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["kind"] == "txt"
    note = body["note"] or ""
    # jujur: menyebut fetch gagal / HTTP error, BUKAN 'no direct PDF link'
    assert "fetch failed" in note.lower() or "http" in note.lower() \
        or "unavailable" in note.lower(), note
    assert "no direct pdf link" not in note.lower(), \
        f"note menyesatkan untuk kasus 404: {note}"


def test_qa013_no_link_note_unchanged(client, monkeypatch):
    """Paper TANPA link PDF -> note 'no direct PDF link' tetap benar."""
    h = signup(client)
    tid, journals = _make_topic_with_journals(client, h, monkeypatch, included=1)
    paper = [j for j in journals if j["prisma_stage"] == "included"][0]
    from app.db import SessionLocal, TopicJournal

    db = SessionLocal()
    row = db.get(TopicJournal, paper["id"])
    row.source_url = "https://example.org/landing"
    db.commit()
    db.close()

    r = client.post("/api/files/save-paper", json={"paper_id": paper["id"]}, headers=h)
    assert r.status_code == 201, r.text
    note = r.json()["note"] or ""
    assert "no direct pdf link" in note.lower(), note


# ---------- QA-015 ----------

def test_qa015_signup_duplicate_neutral(client):
    r = client.post("/api/auth/signup",
                    json={"email": "qa15@example.com", "password": "password123"})
    assert r.status_code == 201, r.text
    # duplikat: TIDAK boleh menyebut 'already registered' / email terdaftar
    r2 = client.post("/api/auth/signup",
                     json={"email": "qa15@example.com", "password": "password456"})
    assert r2.status_code in (201, 409), r2.text
    detail = (r2.json().get("detail") or "").lower()
    assert "already registered" not in detail, detail
    assert "email" not in detail or "check your email" in detail, detail
    # tidak membocorkan email korban di respons
    assert "qa15@example.com" not in r2.text


def test_qa015_login_unchanged_generic(client):
    client.post("/api/auth/signup",
                json={"email": "qa15b@example.com", "password": "password123"})
    # unknown email vs wrong password: sama-sama 401 generik (login aman, jangan diubah)
    r1 = client.post("/api/auth/login",
                     json={"email": "nope@example.com", "password": "x"})
    r2 = client.post("/api/auth/login",
                     json={"email": "qa15b@example.com", "password": "wrong"})
    assert r1.status_code == 401 and r2.status_code == 401
    assert r1.json()["detail"] == r2.json()["detail"]


# ---- helpers: reuse test_wave4 ----

from tests.test_wave4 import _make_topic_with_journals, client, signup  # noqa: E402,F401
