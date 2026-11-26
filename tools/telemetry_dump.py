"""Print what the game's telemetry stream sends (read only).

    python3 -I tools/telemetry_dump.py [seconds=5]

Prints the first frame with each section in full, then every change after that
(field path: old -> new). Force-feedback frames are only counted, because they
change constantly. Needs telemetry.desc (tools/telemetry_schema.py) and the game
started with telemetry on (see README).
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import telemetry  # noqa: E402

secs = float(sys.argv[1]) if len(sys.argv) > 1 else 5
last, n, ff = {}, 0, 0
end = time.time() + secs
for frame in telemetry.stream(timeout=secs + 2):
    n += 1
    flat = telemetry.flatten(frame)
    if any(k.startswith("force_feedback") for k in flat) and len(flat) == sum(k.startswith("force_feedback") for k in flat):
        ff += 1
    for k, v in flat.items():
        if k.startswith("force_feedback"):
            continue
        if last.get(k) != v:
            print(f"{time.strftime('%H:%M:%S')} {k}: {last.get(k, '·')} -> {v}" if k in last else f"  {k} = {v}")
            last[k] = v
    if time.time() > end:
        break
print(f"{n} frames in {secs:.0f}s ({ff} force-feedback only)")
