#!/usr/bin/env python3
"""Save photo thumbnails piped from the clipboard: pbpaste | python3 -I save_photos.py OUT.json

macOS pbpaste can hand over non-ASCII names in MacRoman; this tries UTF-8
first, then MacRoman. Keeps only valid data:image/jpeg entries.
"""
import base64, json, os, sys

raw = sys.stdin.buffer.read()
try:
    text = raw.decode("utf-8")
except UnicodeDecodeError:
    text = raw.decode("mac_roman")
data = json.loads(text)
good = {}
for name, uri in data.items():
    if not isinstance(uri, str) or not uri.startswith("data:image/jpeg;base64,"):
        continue
    b = base64.b64decode(uri.split(",", 1)[1])
    if b[:2] == b"\xff\xd8":
        good[name] = uri
out = sys.argv[1]
with open(out, "w", encoding="utf-8") as f:
    json.dump(good, f, ensure_ascii=False)
os.chmod(out, 0o600)
print(f"{len(good)} of {len(data)} photos saved to {out}")
