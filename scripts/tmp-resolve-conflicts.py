import re
import pathlib

# Resolver konflik merge: pilih sisi HEAD (production) untuk file BE non-auth.
# db.py + requirements.txt sudah digabung manual sebelumnya.

FILES = [
    "backend/app/general_ask.py",
    "backend/app/media.py",
    "backend/app/projects.py",
]

PAT = re.compile(
    r"<<<<<<< HEAD\n(.*?)\n?=======\n(.*?)\n?>>>>>>> feat/neon-auth\n",
    re.S,
)


def resolve(path: str, mode: str) -> None:
    p = pathlib.Path(path)
    t = p.read_text()

    def rep(m: re.Match) -> str:
        return m.group(1) if mode == "head" else m.group(2)

    t2, n = PAT.subn(rep, t)
    p.write_text(t2)
    print(path, "resolved", n, "hunks", mode)


for f in FILES:
    resolve(f, "head")
