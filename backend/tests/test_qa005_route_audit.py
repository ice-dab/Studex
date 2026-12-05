# RUN_ID=34f672ef-04a4-4920-81e9-1e160d5d5ef2
"""QA-005: audit guard auth SEMUA rute protected backend via TestClient.

RED dulu: kumpulkan seluruh rute dari app FastAPI (bukan hardcode), uji
tanpa token -> wajib 401/403/422 (bukan 200), dan uji token sampah -> 401.
Rute publik yang sah (health, filetypes, auth login/signup, logout) dikecualikan
eksplisit; bila ada rute terlupakan yang mengembalikan 200 tanpa token,
tes GAGAL (guard bocor).
"""
from __future__ import annotations

import importlib
import sys

import pytest
from fastapi.testclient import TestClient

# Rute yang memang publik by design (dengan alasan).
PUBLIC_PATHS = {
    "/health",                      # liveness deploy, tanpa DB/auth
    "/api/health",                  # idem
    "/api/filetypes",               # allow-list metadata publik (M3 E-12)
    "/api/auth/login",              # login (butuh kredensial, bukan token)
    "/api/auth/signup",             # signup
    "/api/auth/logout",             # self-guarded: bearer wajib -> 401 tanpa token
}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import app.db as db_mod
    importlib.reload(db_mod)
    # RUN_ID b581e5da: full-chain reload (pola test_m8b3_appsec_fix) — reload
    # parsial meninggalkan mapper User->'Profile' lama di registry baru
    # (InvalidRequestError di file test lain). Konsekuensi identitas kelas
    # pydantic berubah; test pemakai isinstance harus import in-function.
    for name in [m for m in list(sys.modules) if m.startswith("app.")
                 and m not in ("app.db", "app.main")]:
        importlib.reload(sys.modules[name])
    import app.main as main_mod
    importlib.reload(main_mod)
    with TestClient(main_mod.app) as c:
        yield c


def _iter_routes(app):
    """Semua (method, path) terdaftar, path param diganti {x} tetap apa adanya.

    fastapi>=0.129 (QA-005 rework, RUN_ID b581e5da): include_router kini lazy —
    app.routes memuat _IncludedRouter, bukan APIRoute anak. Flatten via
    iter_route_contexts agar audit tetap melihat semua rute.
    """
    from fastapi.routing import iter_route_contexts

    for rc in iter_route_contexts(app.routes):
        route = rc.original_route
        methods = getattr(route, "methods", None) or rc.methods or set()
        for m in sorted(methods - {"HEAD", "OPTIONS"}):
            yield m, rc.path or getattr(route, "path", "")


def test_all_non_public_routes_reject_missing_token(client):
    """Setiap rute non-publik wajib menolak request tanpa token (401/403/422).

    422 di-izinkan: FastAPI validasi body/param bisa jalan sebelum auth
    (guard Depends tetap dievaluasi sebelum handler). Kuncinya: BUKAN 200.
    """
    from app.main import app
    leaks = []
    checked = 0
    for method, path in _iter_routes(app):
        if path in PUBLIC_PATHS:
            continue
        r = client.request(method, path)
        checked += 1
        if r.status_code == 200:
            leaks.append((method, path, r.status_code))
    assert checked > 80, f"route collection looks broken: {checked}"
    assert not leaks, (
        f"guard bocor, rute berikut 200 tanpa token: {leaks}")


def test_all_non_public_routes_reject_garbage_token(client):
    """Token sampah -> 401 (bukan 200) untuk rute non-publik."""
    from app.main import app
    bad = {"Authorization": "Bearer bukan-token-valid"}
    leaks = []
    for method, path in _iter_routes(app):
        if path in PUBLIC_PATHS:
            continue
        # body kosong cukup: guard auth harus menolak lebih dulu
        r = client.request(method, path, headers=bad, json={})
        if r.status_code == 200:
            leaks.append((method, path, r.status_code))
    assert not leaks, f"token sampah diterima di: {leaks}"
