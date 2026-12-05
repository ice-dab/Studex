# QA-033: tambah kunci i18n ra.modeIilmu/ra.modeExtractive (EN+BM) di src/i18n/w12b.ts
p = "src/i18n/w12b.ts"
s = open(p, encoding="utf-8").read()
en = '    "ra.errReach": "Could not reach the research service.",\n'
en_new = en + '    "ra.modeIilmu": "ILMU (internal)",\n    "ra.modeExtractive": "Passage-based answer (AI unavailable)",\n'
assert s.count(en) == 1
s = s.replace(en, en_new)
bm = '    "ra.errReach": "Tidak dapat menghubungi perkhidmatan penyelidikan.",\n'
bm_new = bm + '    "ra.modeIilmu": "ILMU (internal)",\n    "ra.modeExtractive": "Jawapan berasaskan petikan (AI tiada)",\n'
assert s.count(bm) == 1
s = s.replace(bm, bm_new)
open(p, "w", encoding="utf-8").write(s)
print("ok w12b.ts")
