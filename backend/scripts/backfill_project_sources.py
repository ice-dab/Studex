# RUN_ID=adc56366-89c3-420c-a632-9a4fd7e29f2c
"""S1 B3 backfill: ProjectSource untuk Document search_saved lama.

Skrip data SEKALI-JALAN (bukan alembic). Untuk tiap Document yang join
WorkspaceFile.source == "search_saved" dan belum ada ProjectSource match
(dedup by project_id + source_url/paper_url, atau title+year), insert
ProjectSource origin="manual". Idempoten: run ke-2 = 0 insert baru.

Pemakaian (dari backend/):
    .venv/bin/python -m scripts.backfill_project_sources [--dry-run]
"""
from __future__ import annotations

import argparse
import sys

from sqlalchemy import select

from app.db import Document, ProjectSource, SessionLocal, WorkspaceFile
from app.langdetect import detect_language
from app.projects import _doi_of


def _credibility_default() -> int:
    # ponytail: skor default manual-save 40; data lama tidak punya sinyal
    # citasi — upgrade: recount via score_paper bila metadata lengkap.
    return 40


def run_backfill(dry_run: bool = False) -> dict:
    db = SessionLocal()
    try:
        rows = db.execute(
            select(Document, WorkspaceFile)
            .join(WorkspaceFile, Document.file_id == WorkspaceFile.id)
            .where(WorkspaceFile.source == "search_saved")
        ).all()
        existing = db.scalars(select(ProjectSource)).all()
        # dedup keys: (project_id, source_url) dan (project_id, title, year)
        by_url: set[tuple] = set()
        by_title: set[tuple] = set()
        for s in existing:
            if s.source_url:
                by_url.add((s.project_id, s.source_url))
            by_title.add((s.project_id, (s.title or "").strip(), s.year))

        inserted = 0
        skipped = 0
        for doc, wf in rows:
            url = wf.paper_url
            title = (wf.paper_title or wf.name or "").strip()
            year = wf.paper_year
            k_url = (doc.project_id, url) if url else None
            k_title = (doc.project_id, title, year)
            if (k_url and k_url in by_url) or (title and k_title in by_title):
                skipped += 1
                continue
            ps = ProjectSource(
                project_id=doc.project_id, origin="manual", title=title,
                authors=[a.strip() for a in (wf.paper_authors or "").split(",")
                         if a.strip()] or [],
                year=year, doi=_doi_of(url), source_url=url or None,
                journal=wf.paper_venue or None, abstract=None,
                language=detect_language(title) if title else None,
                credibility=_credibility_default(),
                score_explain={"signals": [],
                               "explanation": "Saved from literature search (backfill)"})
            db.add(ps)
            if k_url:
                by_url.add(k_url)
            by_title.add(k_title)
            inserted += 1
        if not dry_run and inserted:
            db.commit()
        elif dry_run:
            db.rollback()
        return {"candidates": len(rows), "inserted": inserted, "skipped": skipped,
                "dry_run": dry_run}
    finally:
        db.close()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="tanpa commit")
    args = ap.parse_args()
    out = run_backfill(dry_run=args.dry_run)
    print(f"backfill_project_sources: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
