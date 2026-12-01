#!/usr/bin/env python3
"""Smoke script for Wave 2 — walks F06 -> F05 -> F07 -> F08 end to end.

External sources: mocked by default (offline-safe). STUDX_LIVE=1 uses live
Semantic Scholar/OpenAlex + real ILMU summary.

Run: python3 scripts/smoke_wave2.py
"""
from __future__ import annotations

import os
import sys
import tempfile
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/smoke.db")

from fastapi.testclient import TestClient  # noqa: E402

from app.db import init_db  # noqa: E402
from app.main import app  # noqa: E402
from tests.test_wave2 import mock_sources  # noqa: E402

LIVE = os.environ.get("STUDX_LIVE") == "1"

steps: list[tuple[str, bool, str]] = []


def step(name: str, ok: bool, detail: str = "") -> None:
    steps.append((name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f" — {detail}" if detail else ""))


class _MP:
    def setattr(self, obj, name, value):
        setattr(obj, name, value)


def main() -> int:
    monkey = _MP()
    if not LIVE:
        mock_sources(monkey)  # offline: mock Semantic Scholar + OpenAlex

    with TestClient(app) as client:
        init_db()
        email = f"dia-{uuid.uuid4().hex[:8]}@example.com"

        # F06 — signup + profile
        r = client.post("/api/auth/signup", json={"email": email, "password": "password123", "name": "DIA"})
        step("F06 signup", r.status_code == 201, f"status={r.status_code}")
        h = {"Authorization": f"Bearer {r.json()['token']}"}

        r = client.post("/api/profile", json={
            "field": "Computer Science", "department": "Education Technology",
            "research_topic": "machine learning in education",
            "level": "undergraduate", "study_year": "3", "preferred_language": "en",
        }, headers=h)
        ok = r.status_code == 200 and r.json()["field"] == "Computer Science"
        step("F06 profile save", ok, f"status={r.status_code}")

        r = client.get("/api/profile", headers=h)
        step("F06 profile get", r.status_code == 200 and r.json()["research_topic"] == "machine learning in education")

        # F05 — history empty
        r = client.get("/api/history?recent=true", headers=h)
        step("F05 history empty", r.status_code == 200 and r.json()["total"] == 0)

        # F07 — research suite
        r = client.post("/api/research/start", json={"purpose": "literature_review"}, headers=h)
        ok = r.status_code == 201 and "literature_review" in r.json()["purpose_options"]
        step("F07 research/start", ok, f"status={r.status_code}")
        tid = r.json()["id"]

        r = client.post(f"/api/research/{tid}/run", headers=h)
        body = r.json()
        stages = {s["stage"]: s["count"] for s in body.get("prisma", [])}
        ok = r.status_code == 200 and stages.get("identified", 0) >= 1 and body.get("citation_stats") is not None
        step("F07 research/run + PRISMA", ok,
             f"identified={stages.get('identified')} included={stages.get('included')}")

        r = client.get(f"/api/research/{tid}/prisma", headers=h)
        step("F07 prisma endpoint", r.status_code == 200 and len(r.json()["stages"]) == 5)

        r = client.get(f"/api/research/{tid}/citations", headers=h)
        step("F07 citations endpoint", r.status_code == 200 and "histogram" in r.json())

        r = client.get(f"/api/research/{tid}/summary", headers=h)
        ok = r.status_code == 200 and (r.json()["summary"] is not None or r.json()["reason"])
        step("F07 summary (graceful)", ok, f"summary={'yes' if r.json()['summary'] else 'null'}")

        # F05 — history now has the topic
        r = client.get("/api/history?recent=true", headers=h)
        ok = r.status_code == 200 and r.json()["total"] == 1 and len(r.json()["items"]) == 1
        step("F05 history after run", ok, f"total={r.json().get('total')}")

        r = client.get(f"/api/topics/{tid}", headers=h)
        ok = r.status_code == 200 and r.json()["prisma"] and r.json()["journals"]
        step("F05 topic detail", ok, f"journals={len(r.json().get('journals', []))}")

        # F08 — draft
        r = client.post(f"/api/research/{tid}/draft", json={"style": "ieee"}, headers=h)
        draft = r.json()
        expected_sections = {"abstract", "introduction", "related_work", "methodology",
                             "results", "discussion", "references"}
        ok = r.status_code == 201 and set(draft.get("sections", {})) == expected_sections
        step("F08 draft create (7 sections)", ok, f"status={r.status_code}")
        did = draft["id"]

        r = client.get(f"/api/drafts/{did}", headers=h)
        step("F08 draft get", r.status_code == 200 and r.json()["id"] == did)

        r = client.patch(f"/api/drafts/{did}", json={
            "sections": {"abstract": "Custom abstract from smoke."},
            "style": "apa",
        }, headers=h)
        ok = r.status_code == 200 and r.json()["style"] == "apa" \
            and r.json()["sections"]["abstract"] == "Custom abstract from smoke."
        step("F08 draft patch (edit + style)", ok, f"status={r.status_code}")

        # auth negative check
        r = client.get("/api/history")
        step("Auth: unauth 401", r.status_code == 401)
        r = client.get("/api/health")
        step("Auth: health public", r.status_code == 200)

    print()
    failed = [s for s in steps if not s[1]]
    print(f"SUMMARY: {len(steps) - len(failed)}/{len(steps)} PASS" + (f", {len(failed)} FAIL" if failed else ""))
    for name, _, detail in failed:
        print(f"  FAILED: {name} ({detail})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
