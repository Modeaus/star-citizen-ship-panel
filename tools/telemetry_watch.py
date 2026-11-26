"""Log every change to the ship's switch-like telemetry fields (no gauges), for working out what a
control does: run it, flip the control in game a few times, read the log.

    python3 tools/telemetry_watch.py [seconds=240] > changes.txt
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import telemetry  # noqa: E402

secs = float(sys.argv[1]) if len(sys.argv) > 1 else 240
SKIP = ("instruments", "actor.vitals", "actor.environment", "force_feedback", "weapons.weapons")
last, end, first = {}, time.time() + secs, True
while time.time() < end:
    try:
        for frame in telemetry.stream(timeout=max(1, end - time.time())):
            f = {k: v for k, v in telemetry.flatten(frame).items() if not any(s in k for s in SKIP)}
            stamp = time.strftime("%H:%M:%S")
            if first:
                print(f"{stamp} START", " ".join(f"{k.replace('vehicle.state.', '')}={v}" for k, v in sorted(f.items())), flush=True)
                first = False
            else:
                for k in sorted(set(f) | set(last)):
                    if f.get(k) != last.get(k):
                        print(f"{stamp} {k.replace('vehicle.state.', '')}: {last.get(k, '-')} -> {f.get(k, '-')}", flush=True)
            last = f
            if time.time() >= end:
                break
    except Exception as e:
        print("stream:", e, flush=True); time.sleep(2)
