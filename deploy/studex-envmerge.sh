#!/bin/bash
# stdin: KEY=VAL lines. Merge into /etc/studex/backend.env (replace same key, keep others). Never prints values.
set -euo pipefail
F=/etc/studex/backend.env
T=$(mktemp); trap 'rm -f "$T" "$T.in"' EXIT
cat > "$T.in"
python3 - "$F" "$T.in" "$T" <<'PY'
import sys,re
cur,new,out=sys.argv[1:4]
nv={}
for l in open(new):
    l=l.rstrip("\n")
    m=re.match(r"^([A-Z][A-Z0-9_]*)=(.*)$",l)
    if m: nv[m.group(1)]=l
lines=[]; seen=set()
for l in open(cur).read().splitlines():
    m=re.match(r"^([A-Z][A-Z0-9_]*)=",l)
    if m and m.group(1) in nv: lines.append(nv[m.group(1)]); seen.add(m.group(1))
    else: lines.append(l)
lines+= [v for k,v in nv.items() if k not in seen]
open(out,"w").write("\n".join(lines)+"\n")
print("keys merged:",len(nv),"| total keys:",sum(1 for l in lines if re.match(r"^[A-Z]",l)))
PY
install -m 0600 -o studex -g studex "$T" "$F"
