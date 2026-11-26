"""Screenshot every manufacturer style × every MFD page and build a browsable gallery.

    python3 tools/gallery.py            -> docs/gallery/index.html + docs/gallery/img/*.webp (images gitignored)

Runs its own dry-run panel on 127.0.0.1:8096 (theme 'maker', keys never sent) with a sample ship from each
manufacturer, embeds the telemetry snapshot in the page (window.TLM_BOOT) so the shot shows data, and shoots
with headless LibreWolf or Firefox (GALLERY_BROWSER overrides). Needs one of those + ImageMagick (magick).
About 4 s per shot.
"""
import html, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import sc_panel, telemetry  # noqa: E402

OUT = os.path.join(ROOT, "docs/gallery")
PORT = 8096
# style key, sample ship class name (the prefix picks the style)
SHIPS = [("rsi", "RSI_Constellation_Andromeda"), ("aegs", "AEGS_Gladius"), ("anvl", "ANVL_Hornet_F7C"),
         ("drak", "DRAK_Cutlass_Black"), ("orig", "ORIG_600i"), ("misc", "MISC_Freelancer"),
         ("crus", "CRUS_Spirit_C1"), ("argo", "ARGO_MOLE"), ("cnou", "CNOU_Mustang_Alpha"),
         ("espr", "ESPR_Talon"), ("banu", "BANU_Defender"), ("xian", "XIAN_Nox"), ("gama", "GAMA_Syulen"),
         ("krig", "KRIG_P52_Merlin"), ("mrai", "MRAI_Fury"), ("grin", "GRIN_ROC"), ("tmbl", "TMBL_Cyclone"),
         ("vncl", "VNCL_Glaive"), ("oldt", "ANVL_Hornet_F7C")]   # Old Terra is never an OEM: shown on an Anvil
PAGES = ["flt", "pwr", "ship", "cam", "wpn", "hud"]
PAGE_NAMES = {"flt": "Flight", "pwr": "Power", "ship": "Ship", "cam": "Camera", "wpn": "Weapons", "hud": "HUD"}

V = "vehicle.state."
def frame(cls):
    return {
        V + "name": cls.split("_", 1)[1].replace("_", " "), V + "class_name": cls, V + "type": "VEHICLE_TYPE_SPACESHIP",
        V + "lights_enabled": True, V + "doors.open_state": "DOOR_OPEN_STATE_CLOSED", V + "doors.lock_state": "DOOR_LOCK_STATE_LOCKED",
        **{V + "annunciators." + k: "ANNUNCIATOR_STATE_NOMINAL" for k in ("pwr", "thr", "wpn", "radr", "prox", "hit", "misl")},
        V + "annunciators.shld": "ANNUNCIATOR_STATE_MINOR_ON", V + "annunciators.cool": "ANNUNCIATOR_STATE_OFF",
        V + "annunciators.qdrv": "ANNUNCIATOR_STATE_OFF",
        V + "flight.state.gear": "VEHICLE_COMPONENT_DEPLOYMENT_STATE_RETRACTED",
        **{V + "flight.settings." + k + ".enabled": True for k in ("ifcs_coupled", "ifcs_esp", "ifcs_g_safe", "ifcs_proximity_assist",
                                                                    "ifcs_stability", "ifcs_gravity_compensation", "ifcs_speed_limiter")},
        V + "flight.settings.ifcs_esp.active": True, V + "flight.settings.advanced_hud_enabled_scm": True,
        V + "flight.settings.course_prediction": True,
        V + "flight.instruments.speed": 214.0, V + "flight.instruments.heading": 37.0, V + "flight.instruments.altitude": 3150.0,
        V + "flight.instruments.radar_altitude": 640.0, V + "flight.instruments.vertical_speed_indicator": 12.0,
        V + "flight.instruments.atmospheric_density": 0.71, V + "flight.instruments.hydrogen_fuel": 0.68,
        V + "flight.instruments.g_meter.current": 1.4, V + "flight.instruments.g_meter.max": 5.2,
        V + "flight.instruments.boost.reserves": 0.82,
        # shield generators and weapons off, so the shots show both switch positions
        **{V + "power." + k: True for k in ("powerplants", "engines", "coolers", "life_support", "gravity_generators",
                                            "sensors", "shield_emitters")},
        "weapons.preset_index": 1, "weapons.preset_name": "All guns", "weapons.settings.gimbals_locked": True,
        "weapons.settings.precision_lines": True,
        "weapons.weapons": [{"name": "Laser_Repeater_S3", "is_powered": True, "ready_to_fire": True, "contained_in_preset": True},
                            {"name": "Laser_Repeater_S3", "is_powered": True, "ready_to_fire": True, "contained_in_preset": True},
                            {"name": "Missile_Rack_S2", "is_powered": True}],
        "weapons.countermeasures": [{"type": "COUNTERMEASURE_TYPE_DECOY", "amount": 24}, {"type": "COUNTERMEASURE_TYPE_NOISE", "amount": 8}],
        "actor.vitals.health.current": 100, "actor.vitals.health.max": 100, "actor.vitals.oxygen.current": 100,
        "actor.vitals.oxygen.max": 100, "actor.vitals.hunger.current": 72, "actor.vitals.hunger.max": 100,
        "actor.vitals.thirst.current": 64, "actor.vitals.thirst.max": 100, "actor.vitals.heart_rate": 68,
        "actor.vitals.gravity": 1.0, "actor.environment.external_temperature": 21, "actor.environment.breathable_atmosphere": True,
        "actor.state.locomotion": "ACTOR_LOCOMOTION_STATE_SEATED", "actor.state.crew_role": "ACTOR_CREW_ROLE_PILOT",
        "actor.state.uec_balance": "1250000",
    }

cur = {"cls": SHIPS[0][1]}
def snapshot():
    f = frame(cur["cls"])
    return {"live": True, "ship": cur["cls"], "seat": "seated", "seated_in": "", "master": telemetry.master_mode(f),
            "states": telemetry.button_states(f), "values": telemetry.values(f)}

class TM:
    def snapshot(self):
        return snapshot()

def serve():
    sc_panel.get_theme = lambda: "maker"
    Base = sc_panel.make_handler(sc_panel.DrySender(), lambda c: None, TM())
    class H(Base):
        def _send(self, code, body, ctype="application/json", *a, **k):
            if ctype.startswith("text/html") and isinstance(body, bytes) and b'<script src="/telemetry.js">' in body:
                # snapshot for telemetry.js, and no transitions (the shot is taken at load, mid-fade otherwise)
                boot = "<style>*,*::before,*::after{transition:none!important}</style><script>window.TLM_BOOT=%s</script>" % json.dumps(snapshot())
                body = body.replace(b'<script src="/telemetry.js">', boot.encode() + b'<script src="/telemetry.js">')
            return super()._send(code, body, ctype, *a, **k)
        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

# any Firefox-family browser with --headless --screenshot (librewolf, firefox)
BROWSER = os.environ.get("GALLERY_BROWSER") or next((b for b in ("librewolf", "firefox") if shutil.which(b)), "firefox")

def shoot(url, png, prof):
    subprocess.run([BROWSER, "--headless", "--no-remote", "--profile", prof, "--window-size=1280,800",
                    "--screenshot", png, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)

def build_page(names):
    shots = [{"maker": k, "name": names.get(k, k), "ship": cls.split("_", 1)[1].replace("_", " "), "page": p,
              "img": f"img/{k}-{p}.webp"} for k, cls in SHIPS for p in PAGES]
    tpl = open(os.path.join(OUT, "template.html")).read()
    return tpl.replace("/*SHOTS*/[]", json.dumps(shots)).replace("/*PAGES*/{}", json.dumps(PAGE_NAMES))

def main():
    os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
    js = open(os.path.join(ROOT, "ui/makers.js")).read()
    names = dict(re.findall(r'\{key: "(\w+)",\s*name: "([^"]+)"', js))   # MAKERS list in ui/makers.js
    srv = serve()
    only = sys.argv[1:]          # optional: just these style keys
    with tempfile.TemporaryDirectory() as tmp:
        for k, cls in SHIPS:
            if only and k not in only:
                continue
            cur["cls"] = cls
            for p in PAGES:
                png = os.path.join(tmp, f"{k}-{p}.png")
                prof = tempfile.mkdtemp(dir=tmp)          # fresh profile: no cached page from the last ship
                shoot(f"http://127.0.0.1:{PORT}/#{p}&maker={k}", png, prof)
                if not os.path.exists(png):
                    print("FAILED", k, p, flush=True); continue
                subprocess.run(["magick", png, "-quality", "82", os.path.join(OUT, "img", f"{k}-{p}.webp")], check=True)
                print("ok", k, p, flush=True)
    srv.shutdown()
    open(os.path.join(OUT, "index.html"), "w").write(build_page(names))
    print("wrote", os.path.join(OUT, "index.html"))

if __name__ == "__main__":
    main()
