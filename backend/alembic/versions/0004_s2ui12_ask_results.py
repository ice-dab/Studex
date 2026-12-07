# RUN_ID=s2ui12-20261207-owl
"""s2ui12 BUG 1: ask_results.search_results (JSON, nullable) — papers ask
dipersist (dulu hanya di respons POST; GET session detail kehilangan data).

Revisi: 0004
Revisi ID: s2ui12_ask_results
Chain: setelah s1b_nickname_001 (head chain A).
SQLite: batch_alter_table (add_column), nullable tanpa default — row lama NULL
(serializer membaca NULL sebagai list kosong). Idempoten lewat _ensure_columns
di app/db.py (jalur create_all startup) — migrasi ini hanya jalur alembic.
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "s2ui12_ask_results"
down_revision: Union[str, None] = "s1b_nickname_001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("ask_results", schema=None) as batch_op:
        batch_op.add_column(sa.Column("search_results", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("ask_results", schema=None) as batch_op:
        batch_op.drop_column("search_results")
