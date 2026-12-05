# RUN_ID=85283faa-69f0-46d1-a303-d95ac7c08fba
"""QA-022 (r3): validator pusat NUL untuk semua input string API.

PostgreSQL menolak NUL (\\x00) di kolom text; SQLite menerima. Tanpa guard
pusat, NUL dari user (signup/workspace/project/ask/...) jadi 500 di PG
sementara test SQLite hijau — kontrak API berbeda per dialect.

Solusi: mixin pydantic `NoNulModel` yang menolak NUL di SEMUA field string
request (422, bukan 500). Diterapkan pada model request yang menerima input
user. Stripping diam-diam TIDAK dipilih: menyimpan data yang dimodifikasi
tanpa memberi tahu user lebih buruh daripada menolak — 422 eksplisit.
"""
from __future__ import annotations

from pydantic import BaseModel, model_validator


def contains_nul(value: object) -> bool:
    """True bila value (string, atau dict/list/None berisi string) memuat NUL."""
    if isinstance(value, str):
        return "\x00" in value
    if isinstance(value, dict):
        return any(contains_nul(k) or contains_nul(v) for k, v in value.items())
    if isinstance(value, (list, tuple, set)):
        return any(contains_nul(v) for v in value)
    return False


class NoNulModel(BaseModel):
    """BaseModel yang menolak NUL di semua field string (QA-022 -> 422).

    Dipakai semua request model user-facing. Cek model-level (bukan
    per-field) supaya field baru otomatis terlindungi tanpa validator
    per field.
    """

    @model_validator(mode="after")
    def _reject_nul(self) -> "NoNulModel":
        for name in type(self).model_fields:
            if contains_nul(getattr(self, name)):
                raise ValueError(f"{name} must not contain NUL characters (\\x00)")
        return self
