"""Assert-check Alembic baseline vs Base.metadata.create_all (SQLite).

Uji (a): `alembic upgrade head` ke SQLite kosong -> struktur skema sama dengan
        create_all (+ index ad-hoc uq_project_sources_project_doi dari db.py).
        Perbandingan struktural via PRAGMA (kolom/FK/index), bukan SQL mentah,
        karena baseline memakai naming convention sedangkan create_all tidak.
Uji (b): `alembic stamp head` pada DB hasil create_all -> `upgrade head` = no-op
        (hanya tabel alembic_version yang boleh muncul).
Jalan: python backend/scripts/check_alembic_baseline.py
"""
from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))  # backend/scripts
BACKEND = os.path.dirname(HERE)
sys.path.insert(0, BACKEND)

from app.db import Base  # noqa: E402


def dump_schema(db_path: str) -> str:
    """Representasi struktural: tabel (kecuali alembic_version), kolom, FK, index."""
    con = sqlite3.connect(db_path)
    out = []
    tables = [
        r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
            " AND name NOT LIKE 'sqlite_%' AND name != 'alembic_version'"
            " ORDER BY name")
    ]
    for t in tables:
        cols = con.execute(f'PRAGMA table_info("{t}")').fetchall()
        out.append(f"TABLE {t}")
        for cid, name, typ, notnull, dflt, pk in cols:
            out.append(f"  COL {name}|{typ}|notnull={notnull}|dflt={dflt!r}|pk={pk}")
        fks = con.execute(f'PRAGMA foreign_key_list("{t}")').fetchall()
        for _id, seq, ftable, ffrom, fto, onupd, ondel, match in sorted(
                fks, key=lambda r: (r[2], r[3])):
            out.append(f"  FK {ffrom}->{ftable}.{fto}")
        idxs = con.execute(f'PRAGMA index_list("{t}")').fetchall()
        for seq_, name, uniq, origin, partial in sorted(idxs, key=lambda r: r[1]):
            icols = tuple(
                r[2] for r in con.execute(f'PRAGMA index_info("{name}")'))
            out.append(f"  IDX {name}|unique={uniq}|partial={partial}|cols={icols}")
    con.close()
    return "\n".join(out)


def alembic(*args: str, db_url: str) -> None:
    env = dict(os.environ, DATABASE_URL=db_url)
    subprocess.run(
        ["alembic", "-c", os.path.join(BACKEND, "alembic.ini"), *args],
        cwd=BACKEND, env=env, check=True,
    )


def main() -> int:
    ok = True
    with tempfile.TemporaryDirectory(prefix="alembic-check.") as tmp:
        up = os.path.join(tmp, "upgrade.db")
        ca = os.path.join(tmp, "createall.db")
        alembic("upgrade", "head", db_url=f"sqlite:///{up}")
        import sqlalchemy as sa

        engine = sa.create_engine(f"sqlite:///{ca}")
        Base.metadata.create_all(engine)
        # partial unique index ad-hoc (bagian skema persis produksi, dari db.py)
        with engine.begin() as conn:
            conn.exec_driver_sql(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_project_sources_project_doi"
                " ON project_sources(project_id, doi) WHERE doi IS NOT NULL")
        engine.dispose()

        s_up, s_ca = dump_schema(up), dump_schema(ca)
        if s_up == s_ca:
            print("(a) PASS: struktur skema upgrade head == create_all")
        else:
            ok = False
            print("(a) FAIL: struktur skema berbeda")
            import difflib

            for line in difflib.unified_diff(
                s_ca.splitlines(), s_up.splitlines(),
                "create_all", "upgrade_head", lineterm=""):
                print(line)

        # uji (b): stamp head pada DB create_all -> upgrade head = no-op
        before = dump_schema(ca)
        alembic("stamp", "head", db_url=f"sqlite:///{ca}")
        alembic("upgrade", "head", db_url=f"sqlite:///{ca}")
        after = dump_schema(ca)
        if before == after:
            print("(b) PASS: stamp head + upgrade head = no-op (alembic_version dikecualikan)")
        else:
            ok = False
            print("(b) FAIL: struktur skema berubah setelah stamp+upgrade")
            import difflib

            for line in difflib.unified_diff(
                before.splitlines(), after.splitlines(),
                "before", "after", lineterm=""):
                print(line)

    print("ALL PASS" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
