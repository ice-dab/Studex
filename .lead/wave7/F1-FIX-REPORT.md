# F1-FIX-REPORT — Wave 7 (F-1: whitespace-only name)

RUN_ID=2ae3ce5b-f0d2-4c8a-9db5-987e78856cd0

## Ringkasan
Fix F-1 (api-tester, LOW): POST/PATCH dengan `name="   "` kini 422, bukan 201/200 dengan nama kosong.
Metode: TDD (RED dulu). Satu perbaikan kelas: `field_validator` di `NameRequest` (backend/app/projects.py:41) menstrip lalu menolak hasil kosong — semua pemakai NameRequest (create/rename workspace + project) tercakup otomatis.

## Diff ringkas

backend/app/projects.py:
```diff
-from pydantic import BaseModel, Field
+from pydantic import BaseModel, Field, field_validator

 class NameRequest(BaseModel):
     name: str = Field(min_length=1, max_length=200)
+
+    @field_validator("name")
+    @classmethod
+    def _name_not_blank(cls, v: str) -> str:
+        v = v.strip()
+        if not v:
+            raise ValueError("name must contain non-whitespace characters")
+        return v
```

backend/tests/test_wave7.py: +3 test (W7-7): `test_project_create_whitespace_name_422`, `test_project_rename_whitespace_name_422` (juga cek nama asli tidak berubah), `test_workspace_create_whitespace_name_422`.

docs/WAVE7-API-CONTRACT.md: +1 paragraf O-1 by-design (nama duplikat per workspace diperbolehkan, tanpa unique constraint — lihat SECURITY-GATE-W7-API.md O-1). Constraint TIDAK ditambahkan.

## Bukti RED (sebelum fix)
```
$ cd backend && RESEARCH_LLM_PROVIDER=extractive .venv/bin/python -m pytest tests/test_wave7.py -q
FAILED tests/test_wave7.py::test_project_create_whitespace_name_422 - AssertionError
FAILED tests/test_wave7.py::test_project_rename_whitespace_name_422 - AssertionError
FAILED tests/test_wave7.py::test_workspace_create_whitespace_name_422 - AssertionError
3 failed, 23 passed, 115 warnings in 9.48s
```
RED: 3 test baru gagal (201/200 diterima, bukan 422) — sesuai ekspektasi.

## Bukti GREEN (setelah fix)
```
$ cd backend && RESEARCH_LLM_PROVIDER=extractive .venv/bin/python -m pytest tests/test_wave7.py -q
26 passed, 115 warnings in 8.99s

$ cd backend && RESEARCH_LLM_PROVIDER=extractive .venv/bin/python -m pytest tests/ -q
130 passed, 1 skipped, 479 warnings in 30.79s
```
GREEN: test_wave7.py 26/26; suite penuh 130 passed + 1 skipped (baseline 127 passed + 3 test baru) — 0 regresi.

## Konfirmasi scope (git status, hanya 3 file target)
```
$ git status --short | grep -E "projects.py|test_wave7.py|WAVE7-API"
 M docs/WAVE7-API-CONTRACT.md
?? backend/app/projects.py
?? backend/tests/test_wave7.py
```
backend/app/projects.py dan backend/tests/test_wave7.py memang untracked sejak awal (wave7 belum di-commit lead) — isinya sudah dimodifikasi sesuai scope. Tidak ada file lain yang diubah oleh tugas ini. Tidak ada commit/push/deploy. Port 8210 tidak disentuh. /tmp tidak ditulis (bukan backup, tidak diperlukan — file wave7 masih untracked, git status adalah bukti perubahan).

## Test baru (backend/tests/test_wave7.py, ditambah — bukan ditimpa)
```python
# ---- W7-7: F-1 whitespace-only name -> 422 ----

def test_project_create_whitespace_name_422(client):
    h = signup(client)
    wid = make_ws(client, h)
    r = client.post(f"/api/workspaces/{wid}/projects", json={"name": "   "}, headers=h)
    assert r.status_code == 422, r.text

def test_project_rename_whitespace_name_422(client):
    h = signup(client)
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid, "Thesis")
    r = client.patch(f"/api/workspaces/{wid}/projects/{pid}", json={"name": "   "}, headers=h)
    assert r.status_code == 422, r.text
    # nama asli tidak berubah
    assert client.get(f"/api/workspaces/{wid}/projects/{pid}", headers=h).json()["project"]["name"] == "Thesis"

def test_workspace_create_whitespace_name_422(client):
    h = signup(client)
    r = client.post("/api/workspaces", json={"name": "   "}, headers=h)
    assert r.status_code == 422, r.text
```

## Catatan
- Skipped 1 di suite penuh adalah item yang memerlukan provider LLM nyata (bukan bagian wave7) — sudah ada di baseline sebelum perubahan ini (basiline lead: 127 passed + skipped).
