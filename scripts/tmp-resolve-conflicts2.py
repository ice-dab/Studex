import re
import pathlib

# Resolver konflik sisa: file FE non-auth pilih sisi HEAD (production),
# i18n gabung (ambil sisi HEAD + blok tambahan feat/neon-auth bila HEAD kosong).

# File yang cukup pilih HEAD:
HEAD_FILES = [
    "src/app/tools/research/helpers.ts",
    "src/app/tools/pdf/helpers.ts",
    "src/lib/accepted.ts",
    "src/app/workspace/[id]/project/[pid]/page.tsx",
]

PAT = re.compile(
    r"<<<<<<< HEAD\n(.*?)\n?=======\n(.*?)\n?>>>>>>> feat/neon-auth\n",
    re.S,
)


def resolve(path: str, mode: str) -> None:
    p = pathlib.Path(path)
    t = p.read_text()

    def rep(m: re.Match) -> str:
        if mode == "head":
            return m.group(1)
        if mode == "theirs":
            return m.group(2)
        # "merge": HEAD kosong -> pakai theirs; else HEAD
        if not m.group(1).strip():
            return m.group(2)
        return m.group(1)

    t2, n = PAT.subn(rep, t)
    p.write_text(t2)
    print(path, "resolved", n, "hunks", mode)


for f in HEAD_FILES:
    resolve(f, "head")

# i18n: gabung — tambahan key (faq3, dsb.) hanya ada di theirs
resolve("src/i18n/index.tsx", "merge")
