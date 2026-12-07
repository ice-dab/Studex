"""stt_jobs

Revision ID: stt_jobs_001
Revises: baseline
Create Date: 2026-12-04

Additive: tabel stt_jobs (BUG3 STT queue). Downgrade menghapus tabel baru saja.
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "stt_jobs_001"
down_revision: Union[str, None] = "baseline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if "stt_jobs" in sa.inspect(bind).get_table_names():
        return  # create_all di startup sudah membuatnya (idempoten)
    op.create_table(
        "stt_jobs",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("user_id", sa.String(length=32), nullable=False),
        sa.Column("file_id", sa.String(length=32), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("progress", sa.Integer(), nullable=False),
        sa.Column("eta_seconds", sa.Integer(), nullable=True),
        sa.Column("transcript_id", sa.String(length=32), nullable=True),
        sa.Column("error", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("stt_jobs", schema=None) as b:
        b.create_index(b.f("ix_stt_jobs_user_id"), ["user_id"], unique=False)
        b.create_index(b.f("ix_stt_jobs_status"), ["status"], unique=False)


def downgrade() -> None:
    op.drop_table("stt_jobs")
