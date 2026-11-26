"""Read-only client for Star Citizen's local telemetry stream (gRPC, 127.0.0.1:2942).

The game only serves it when started with GRPC_CLIENT_SERVER_ENABLED=true in its
environment (README: "Ship state from the game"). The schema comes from the game's
own exe: telemetry.desc, made by tools/telemetry_schema.py.

stream() yields decoded TelemetryStreamResponse messages; flatten() turns one into
{"vehicle.state.lights_enabled": True, ...}. Proto3 leaves out false/zero values, so
a field missing from a section that *was* sent means false/0 (see Telemetry.merge).
"""
from pathlib import Path

import grpc
from google.protobuf import descriptor_pb2, descriptor_pool, message_factory
from google.protobuf.json_format import MessageToDict

ADDR = "127.0.0.1:2942"
DESC = Path(__file__).resolve().parent / "telemetry.desc"
SERVICE = "sc.game.telemetry.v1.GameTelemetryService"

_pool = descriptor_pool.DescriptorPool()
for _fd in descriptor_pb2.FileDescriptorSet.FromString(DESC.read_bytes()).file:
    _pool.Add(_fd)
Request = message_factory.GetMessageClass(_pool.FindMessageTypeByName("sc.game.telemetry.v1.TelemetryStreamRequest"))
Response = message_factory.GetMessageClass(_pool.FindMessageTypeByName("sc.game.telemetry.v1.TelemetryStreamResponse"))


def stream(timeout=None):
    """Yield frames until the game closes the stream (raises grpc.RpcError then)."""
    with grpc.insecure_channel(ADDR) as ch:
        call = ch.unary_stream(f"/{SERVICE}/TelemetryStream",
                               request_serializer=Request.SerializeToString,
                               response_deserializer=Response.FromString)
        yield from call(Request(), timeout=timeout)


def flatten(msg, prefix=""):
    """{'section.field.sub': value}; enums as their names, repeated fields as lists."""
    out = {}
    def walk(d, p):
        for k, v in d.items():
            key = f"{p}{k}"
            if isinstance(v, dict):
                walk(v, key + ".")
            else:
                out[key] = v
    walk(MessageToDict(msg, preserving_proto_field_name=True), prefix)
    return out


# ---- panel side: latest ship state as button states ----
import threading  # noqa: E402
import time  # noqa: E402

V, FS, P = "vehicle.state.", "vehicle.state.flight.settings.", "vehicle.state.power."
DEPLOY = {"DEPLOYED": "on", "RETRACTED": "off", "DEPLOYING": "move", "RETRACTING": "move"}


def button_states(f):
    """Panel action id -> on / off / move (deploying) / warn (door open) / na (ship lacks it).
    f is one flattened frame. Every frame carries the whole vehicle section, and proto3
    drops false/0, so a missing bool means off and a missing enum means unknown."""
    if not f.get(V + "class_name"):
        return {}
    on = lambda k: "on" if f.get(k) else "off"
    def dep(k):
        return DEPLOY.get(str(f.get(V + "flight.state." + k, "")).rsplit("_", 1)[-1], "na")
    def avail(k, invert=False):
        # enabled = the setting is switched on; active = it's acting right now (proximity assist
        # is enabled but only active near objects). Switched off, the game drops both (seen 2026-11-24).
        return "on" if bool(f.get(FS + k + ".enabled")) != invert else "off"
    door = str(f.get(V + "doors.open_state", ""))
    lock = str(f.get(V + "doors.lock_state", ""))
    s = {
        "gear": dep("gear"), "vtol": dep("vtol"), "transform": dep("transformation"),
        "lights": on(V + "lights_enabled"), "nightvision": on(FS + "flight_light_amplification"),
        "doors": "warn" if door.endswith("OPENED") else "off" if door.endswith("CLOSED") else "na",
        "doorlocks": "on" if lock.endswith("_LOCKED") else "off" if lock.endswith("UNLOCKED") else "na",
        "power_all": on(P + "powerplants"),
        "flight_ready": "on" if f.get(P + "powerplants") and f.get(P + "engines") else "off",
        "pwr_engines": on(P + "engines"), "pwr_shields": on(P + "shield_generators"), "pwr_weapons": on(P + "weapons"),
        "decouple": avail("ifcs_coupled", invert=True), "cruise": avail("ifcs_cruise_mode"), "esp": avail("ifcs_esp"),
        "gsafe_on": avail("ifcs_g_safe"), "gsafe_off": avail("ifcs_g_safe", invert=True),
    }
    s.update({"speedlim": avail("ifcs_speed_limiter"), "proxassist": avail("ifcs_proximity_assist"),
              "stability": avail("ifcs_stability"), "gravcomp": avail("ifcs_gravity_compensation"),
              "windcomp": avail("ifcs_wind_compensation"),
              # the HUD toggle flips the setting of the master mode you're in
              "advhud": on(FS + ("advanced_hud_enabled_nav" if master_mode(f) == "nav" else "advanced_hud_enabled_scm"))})
    if any(k.startswith("weapons.") for k in f):
        W = "weapons.settings."
        s.update({"gimbal": on(W + "gimbals_locked"), "staggered": on(W + "staggered_fire"),
                  "precline": on(W + "precision_lines"), "pipfade": on(W + "use_fading_pips"),
                  "leadlag": on(W + "use_lag_pips"), "pipcomb": "off" if f.get(W + "use_single_pips") else "on"})
    return s


KEEP = ("vehicle.", "weapons.", "actor.")   # what the MFD pages / annunciators read (not force feedback or events)


def values(f):
    """The frame for the panel's screens: vehicle, weapons and actor fields as-is (lists stay lists)."""
    return {k: v for k, v in f.items() if k.startswith(KEEP)}


def master_mode(f):
    """'nav' / 'scm' / '' (unknown). The stream has no master-mode field; the quantum drive's
    annunciator follows it: NAV powers the quantum drive (lamp nominal), SCM switches it off (lamp OFF).
    A ship without a quantum drive (or a ground vehicle) leaves the lamp out: unknown."""
    if not f.get(V + "class_name"):
        return ""
    q = str(f.get(V + "annunciators.qdrv", ""))
    if not q or q.endswith("UNSPECIFIED"):
        return ""
    return "scm" if q.endswith("_OFF") else "nav"


class Telemetry:
    """Background reader: keeps the latest button states, reconnects every few seconds
    while the game isn't serving. Decodes at most 4 frames/s (the game sends ~16)."""
    EVERY_S, RETRY_S = 0.25, 5
    LOG = Path.home() / ".local/state/sc-ship-panel/telemetry.log"   # switch changes, for checking

    def __init__(self):
        self.lock = threading.Lock()
        self.live, self.ship, self.seat, self.states, self.ts = False, "", "", {}, 0.0
        self.values = {}
        self.seated_in = ""
        self.master = ""   # vehicle named by the seat, for ground vehicles that send no vehicle state
        threading.Thread(target=self._run, daemon=True).start()

    def snapshot(self):
        with self.lock:
            return {"live": self.live and time.time() - self.ts < 3, "ship": self.ship, "seat": self.seat,
                    "seated_in": self.seated_in, "master": self.master if self.live else "",
                    "states": self.states if self.live else {}, "values": self.values if self.live else {}}

    def _log(self, line):
        try:
            self.LOG.parent.mkdir(parents=True, exist_ok=True)
            if self.LOG.exists() and self.LOG.stat().st_size > 256_000:
                self.LOG.replace(self.LOG.with_suffix(".log.1"))
            with self.LOG.open("a") as fh:
                fh.write(time.strftime("%Y-%m-%d %H:%M:%S ") + line + "\n")
        except OSError:
            pass

    def _run(self):
        while True:
            last = 0.0
            try:
                for frame in stream():
                    now = time.time()
                    if now - last < self.EVERY_S:
                        continue
                    last = now
                    f = flatten(frame)
                    states = button_states(f)
                    ship = f.get(V + "class_name", "")
                    with self.lock:
                        changed = {k: v for k, v in states.items() if self.states.get(k) != v}
                        if not self.live:
                            self._log("telemetry connected")
                        mm = master_mode(f)
                        if mm != self.master and ship == self.ship:
                            self._log(f"master mode: {mm or 'unknown'}")
                        self.master = mm
                        if ship != self.ship:
                            self._log(f"ship: {ship or '(not in a ship)'}")
                        elif changed:
                            self._log(" ".join(f"{k}={v}" for k, v in sorted(changed.items())))
                        self.live, self.ship, self.states, self.ts = True, ship, states, now
                        self.values = values(f)
                        self.seat = str(f.get("actor.state.locomotion", "")).rsplit("_", 1)[-1].lower()
                        self.seated_in = str(f.get("actor.state.seat_name", "")).split("_SCItem")[0]
            except grpc.RpcError:
                pass
            except Exception as e:  # keep the panel alive whatever the stream does
                self._log(f"telemetry error: {e!r}")
            with self.lock:
                if self.live:
                    self._log("telemetry lost")
                self.live, self.states = False, {}
            time.sleep(self.RETRY_S)
