# RUN_ID=da9da967-b97f-413a-902a-fe1fb0ffcef3
"""qa019 fk run_id index + ondelete set null

Revision ID: qa019_fk_idx
Revises: stt_jobs_001
Create Date: 2026-12-05

QA-019 (INFO): draft_versions.run_id dan project_sources.run_id (FK ke
autopilot_runs) tidak punya index pendukung dan memakai NO ACTION delete.
Additive + idempoten: CREATE INDEX IF NOT EXISTS; ON DELETE SET NULL dipilih
karena histori versi draft / sumber proyek TIDAK boleh ikut terhapus saat
run autopilot dihapus (immutable history, konsisten dengan model ORM baru
yang memakai ondelete='SET NULL'). Downgrade: drop index + kembali ke NO
ACTION (recreate constraint). LOKAL saja — tidak dijalankan di prod oleh
tugas ini (deploy via update.sh normal, expand-only).
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "qa019_fk_idx"
down_revision: Union[str, None] = "stt_jobs_001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_PAIRS = (
    ("draft_versions", "run_id", "ix_draft_versions_run_id"),
    ("project_sources", "run_id", "ix_project_sources_run_id"),
)


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    tables = set(insp.get_table_names())
    for table, col, idx in _PAIRS:
        if table not in tables:
            continue  # idempoten: DB lama tanpa tabel -> skip
        cols = {c["name"] for c in insp.get_columns(table)}
        if col not in cols:
            continue
        # index FK: single-column index on run_id
        op.create_index(idx, table, [col], unique=False,
                        if_not_exists=True)
        # ON DELETE SET NULL: ganti constraint FK (drop + recreate).
        # Nama constraint dicari dari catalog (baseline ORM naming:
        # fk_<table>_run_id_autopilot_runs), bukan default PG.
        if bind.dialect.name == "postgresql":
            fks = [f for f in insp.get_foreign_keys(table)
                    if f.get("referred_table") == "autopilot_runs"
                    and col in (f.get("constrained_columns") or [])]
            for f in fks:
                if (f.get("options") or {}).get("ondelete") == "SET NULL":
                    continue  # sudah benar (create_all baru) — idempoten
                if f["name"]:
                    op.drop_constraint(f["name"], table, type_="foreignkey")
                    op.create_foreign_key(
                        f["name"], table, "autopilot_runs",
                        ["run_id"], ["id"], ondelete="SET NULL")
        # SQLite: FK tanpa ondelete via batch recreate terlalu mahal untuk
        # INFO-level; NO ACTION di SQLite hanya berlaku bila foreign_keys=ON
        # (default OFF di app ini) — dilewati, catat di DECISIONS.md.


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    tables = set(insp.get_table_names())
    for table, col, idx in _PAIRS:
        if table not in tables:
            continue
        if bind.dialect.name == "postgresql":
            fks = [f for f in insp.get_foreign_keys(table)
                    if f.get("referred_table") == "autopilot_runs"
                    and col in (f.get("constrained_columns") or [])]
            for f in fks:
                fname = f.get("name")
                if fname and (f.get("options") or {}).get("ondelete") == "SET NULL":
                    op.drop_constraint(fname, table, type_="foreignkey")
                    op.create_foreign_key(
                        fname, table, "autopilot_runs", ["run_id"], ["id"])
        op.drop_index(idx, table, if_not_exists=True)
