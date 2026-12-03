"""Shared fixture for security-fix tests (SA-03/SA-04/API8/API9)."""
from __future__ import annotations

import importlib
from contextlib import ExitStack

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def make_client(tmp_path, monkeypatch):
    """Return a factory: reloads app on a temp sqlite DB (env set by caller first)."""
    stack = ExitStack()

    def _make() -> TestClient:
        monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
        monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
        monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
        import app.db as db_mod
        importlib.reload(db_mod)
        for m in ("deps", "workspace", "pdfstudio", "main"):
            importlib.reload(importlib.import_module(f"app.{m}"))
        import app.main as main_mod
        return stack.enter_context(TestClient(main_mod.app))

    yield _make
    stack.close()
