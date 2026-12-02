# RUN_ID=2241c320-c984-4a76-b131-1e50964fba31 — preflight env check (W9F2)
import importlib.util, subprocess, os
print("playwright py:", importlib.util.find_spec("playwright") is not None)
print("node:", subprocess.run(["node","-v"],capture_output=True,text=True).stdout.strip())
print("py:", subprocess.run(["python3","-V"],capture_output=True,text=True).stdout.strip())
