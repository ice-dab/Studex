"""S1b #6: users.nickname + users.use_nickname (nullable).

Revisi: 0003
Revisi ID: s1b_nickname_001
Revisi: setelah neonauth_w1_users (chain A head saat ini). TIDAK DIJALANKAN
di task S1b (file saja — jangan alembic upgrade terhadap DB mana pun).
RUN_ID=s1b-20261207-owl
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "s1b_nickname_001"
down_revision: Union[str, None] = "neonauth_w1_users"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Expand: kolom nullable baru — aman untuk DB lama (semua baris NULL).
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(sa.Column("nickname", sa.String(length=60), nullable=True))
        batch_op.add_column(sa.Column("use_nickname", sa.Boolean(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("use_nickname")
        batch_op.drop_column("nickname")
