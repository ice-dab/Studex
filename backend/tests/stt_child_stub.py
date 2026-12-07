"""Test stub STT child process (dipilih via STT_CHILD_CMD).

Membaca <media_path> argv[1]; output JSON {'segments','language','text'}
ke stdout (satu baris terakhir). Mode via env STT_STUB_MODE:
  ok      -> segmen standar (default; abaikan isi file, tanpa ffmpeg)
  crash   -> exit 3 dengan stderr
  sleep   -> sleep 30 (utk test timeout)
  usefile -> parse pola "start end text" per baris dari file input
"""
import json
import os
import sys
import time

mode = os.environ.get("STT_STUB_MODE", "ok")
path = sys.argv[1] if len(sys.argv) > 1 else ""

if mode == "crash":
    sys.stderr.write("child boom")
    sys.exit(3)
if mode == "sleep":
    time.sleep(30)

if mode == "usefile":
    segs = []
    try:
        with open(path, "r", errors="replace") as f:
            for line in f:
                parts = line.split(maxsplit=2)
                if len(parts) == 3:
                    segs.append({"start": float(parts[0]), "end": float(parts[1]),
                                 "text": parts[2].strip()})
    except OSError:
        segs = []
    if not segs:
        segs = [{"start": 0.0, "end": 1.0, "text": "hello"},
                {"start": 1.5, "end": 3.0, "text": "world"}]
else:
    segs = [
        {"start": 0.0, "end": 1.0, "text": "hello"},
        {"start": 1.5, "end": 3.0, "text": "world"},
    ]
print(json.dumps({"segments": segs, "language": "en", "text": "hello world",
                  "stub_path": path}))
