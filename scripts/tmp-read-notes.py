# read qa-notes-a.json summary
# RUN_ID=51b72bf9-9ad6-4f1d-b517-5023876ac7b3
import json
n = json.load(open("docs/reconstruction/auth/qa-notes-a.json"))
for k in ["overflow","state-error","state-disabled","strength","confirm-enabled-after-pw","confirm-mismatch","terms-unchecked","enter-submit-network-calls","enter-submit-valid-calls","space-checkbox","reduced-motion","computed-default","computed-focus","computed-error","computed-disabled"]:
    print(k, "=>", json.dumps(n.get(k)))
