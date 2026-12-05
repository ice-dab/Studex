# RUN_ID=f589d790-9679-4e80-8164-05b346ddba11
"""Gate wrapper: jalankan e2e lokal + IDOR sweep lewat pytest.

Skip otomatis bila container Postgres disposable tidak jalan (auditor tanpa
Docker tetap bisa menjalankan gerbang biasa; jalankan `make up`-nya dulu —
lihat README di direktori ini).
"""
from __future__ import annotations

import os
import socket
import subprocess

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_SCRIPT = os.path.join(_HERE, "run_e2e_local.py")
PORT = 55433


def _pg_up() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=1):
            return True
    except OSError:
        return False


@pytest.mark.slow
@pytest.mark.skipif(not _pg_up(), reason="PG disposable :55433 tidak jalan (lihat e2e_local/README.md)")
def test_e2e_local_journey_and_idor():
    """Exit code 0 = 100/100 check lolos (journey + IDOR dua arah)."""
    repo = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
    venv_py = os.path.join(repo, ".venv", "bin", "python")
    py = venv_py if os.path.exists(venv_py) else "python3"
    r = subprocess.run([py, _SCRIPT], capture_output=True, text=True, timeout=600)
    tail = "\n".join(r.stdout.splitlines()[-12:])
    assert r.returncode == 0, f"e2e lokal gagal (exit {r.returncode}):\n{tail}"
