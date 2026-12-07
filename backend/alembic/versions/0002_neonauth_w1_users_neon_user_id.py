"""W1 Neon Auth: users.neon_user_id (nullable, unik partial).

Revisi: 0002
Revisi ID: neonauth_w1_users_neon_user_id
Revisi: setelah qa019_fk_idx (chain A). TIDAK DIJALANKAN di task W1 (file saja).
RUN_ID=amlib-20261206-owl
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "neonauth_w1_users"
down_revision: Union[str, None] = "qa019_fk_idx"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Expand: kolom nullable baru — aman untuk DB lama (semua baris NULL).
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(sa.Column("neon_user_id", sa.String(length=64), nullable=True))
    # Unik bila memungkinkan: partial unique index — NULL tetap boleh berulang
    # (semua user legacy NULL); SQLite & Postgres keduanya mendukung partial index.
    op.create_index(
        "uq_users_neon_user_id", "users", ["neon_user_id"], unique=True,
        postgresql_where=sa.text("neon_user_id IS NOT NULL"),
        sqlite_where=sa.text("neon_user_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_users_neon_user_id", table_name="users")
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("neon_user_id")
