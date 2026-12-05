import json, re, sys
d = json.load(open('/Users/khalisalfaruq/.hermes/cache/scratch/wave-2026-12-04b/G2.json'))
txt = json.dumps(d)
print('findings paths:', set(re.findall(r'[^\s",]*findings\.json', txt)))
for k in ['QA-057','QA-058','QA-048','QA-049','QA-050','QA-051','QA-052','QA-053','QA-054','QA-055']:
    for m in re.finditer(k, txt):
        i = m.start()
        print('---', k, '---')
        print(txt[max(0,i-100):i+700].replace('\\n','\n'))
        break
