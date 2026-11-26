#!/usr/bin/env python3
"""Star Citizen touch ship panel.

    sc_panel.py               start (or, if already running, show) the panel on the touch screen
    sc_panel.py --toggle      show/hide a running panel (for a Stream Deck key)
    sc_panel.py --serve-only  backend only, open http://127.0.0.1:8099 yourself
    sc_panel.py --dry-run     log key presses instead of sending them
    sc_panel.py --theme NAME  pick a look (ui/themes/NAME.html); remembered across runs
"""
import argparse, json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from actions import ACTIONS

PORT = 8099
SCREEN = os.environ.get("SC_PANEL_SCREEN", "HDMI-A-1")   # touch monitor connector (Qt screen name)
URL = f"http://127.0.0.1:{PORT}/"
THEMES_DIR = os.path.join(HERE, "ui/themes")
THEME_FILE = os.path.expanduser("~/.config/sc-ship-panel/theme")
DEFAULT_THEME = "maker"


def themes():
    return sorted(f[:-5] for f in os.listdir(THEMES_DIR) if f.endswith(".html"))


def get_theme():
    try:
        t = open(THEME_FILE).read().strip()
    except OSError:
        t = DEFAULT_THEME
    all_ = themes()
    return t if t in all_ else (DEFAULT_THEME if DEFAULT_THEME in all_ else all_[0])


def set_theme(name):
    all_ = themes()
    if name == "next":
        name = all_[(all_.index(get_theme()) + 1) % len(all_)]
    if name not in all_:
        raise ValueError(f"unknown theme {name!r}; have {all_}")
    os.makedirs(os.path.dirname(THEME_FILE), exist_ok=True)
    open(THEME_FILE, "w").write(name + "\n")
    return name


class DrySender:
    def send(self, k, m="tap", ms=None): print(f"[dry] {k} {m} {ms or ''}", flush=True)
    def down(self, k): print(f"[dry] {k} down", flush=True)
    def up(self, k): print(f"[dry] {k} up", flush=True)


MAX_HOLD_S = 10   # a touch-and-hold key is released after this even if the 'up' never arrives


def start_telemetry():
    """Ship state from the game's telemetry stream, if grpc is installed (README)."""
    try:
        import telemetry
        return telemetry.Telemetry()
    except Exception as e:
        print("telemetry off:", e, flush=True)
        return None


def make_handler(ks, window_cmd, tm=None):
    timers = {}

    def release(aid):
        t = timers.pop(aid, None)
        if t: t.cancel()
        ks.up(ACTIONS[aid]["keys"])

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def _send(self, code, body, ctype="application/json"):
            b = body.encode() if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers(); self.wfile.write(b)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                return self._send(200, open(os.path.join(THEMES_DIR, get_theme() + ".html"), "rb").read(), "text/html; charset=utf-8")
            if self.path == "/api/telemetry":
                return self._send(200, json.dumps(tm.snapshot() if tm else {"live": False, "off": True}))
            if self.path in ("/theme.js", "/mfd.js", "/telemetry.js", "/cockpit.js", "/makers.js"):
                return self._send(200, open(os.path.join(HERE, "ui" + self.path), "rb").read(), "text/javascript")
            if self.path == "/api/themes":
                return self._send(200, json.dumps({"current": get_theme(), "themes": themes()}))
            if self.path.startswith("/fonts/"):
                name = os.path.basename(self.path)
                p = os.path.join(HERE, "ui/fonts", name)
                if name.endswith(".ttf") and os.path.isfile(p):
                    return self._send(200, open(p, "rb").read(), "font/ttf")
            if self.path.startswith("/makers/"):      # manufacturer style sheets (ui/makers/*.css)
                name = os.path.basename(self.path)
                p = os.path.join(HERE, "ui/makers", name)
                if name.endswith(".css") and os.path.isfile(p):
                    return self._send(200, open(p, "rb").read(), "text/css; charset=utf-8")
            if self.path == "/api/actions":
                return self._send(200, json.dumps(ACTIONS))
            self._send(404, "not found", "text/plain")

        def do_POST(self):
            if self.path.startswith("/api/press/"):
                aid = self.path.rsplit("/", 1)[1]
                a = ACTIONS.get(aid)
                if not a: return self._send(404, "unknown action", "text/plain")
                try:
                    ks.send(a["keys"], a["mode"], a["ms"])
                except Exception as e:
                    return self._send(500, str(e), "text/plain")
                return self._send(200, '{"ok":true}')
            if self.path.startswith(("/api/down/", "/api/up/")):
                aid = self.path.rsplit("/", 1)[1]
                if aid not in ACTIONS: return self._send(404, "unknown action", "text/plain")
                try:
                    if "/down/" in self.path:
                        ks.down(ACTIONS[aid]["keys"])
                        old = timers.pop(aid, None)
                        if old: old.cancel()
                        timers[aid] = threading.Timer(MAX_HOLD_S, release, (aid,)); timers[aid].start()
                    else:
                        release(aid)
                except Exception as e:
                    return self._send(500, str(e), "text/plain")
                return self._send(200, '{"ok":true}')
            if self.path == "/api/console/resort":
                try:
                    ks.console("pp_resortdevices joystick 1 2")
                except Exception as e:
                    return self._send(500, str(e), "text/plain")
                return self._send(200, '{"ok":true}')
            if self.path.startswith("/api/theme/"):
                try:
                    name = set_theme(self.path.rsplit("/", 1)[1])
                except ValueError as e:
                    return self._send(400, str(e), "text/plain")
                window_cmd("reload")
                return self._send(200, json.dumps({"current": name}))
            if self.path in ("/api/hide", "/api/show", "/api/toggle"):
                window_cmd(self.path.rsplit("/", 1)[1])
                return self._send(200, '{"ok":true}')
            self._send(404, "not found", "text/plain")
    return H


def already_running(cmd):
    try:
        urllib.request.urlopen(urllib.request.Request(URL + "api/" + cmd, method="POST"), timeout=1)
        return True
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--toggle", action="store_true")
    ap.add_argument("--serve-only", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--theme", metavar="NAME", help="one of: " + ", ".join(themes()))
    args = ap.parse_args()

    if args.theme:
        print("theme:", set_theme(args.theme))
        if already_running("theme/" + args.theme):
            return

    if already_running("toggle" if args.toggle else "show"):
        return
    if args.toggle:
        args.toggle = False   # not running yet: just start it

    if args.dry_run:
        ks = DrySender()
    else:
        from keysender import KeySender
        ks = KeySender()

    if args.serve_only:
        srv = ThreadingHTTPServer(("127.0.0.1", PORT), make_handler(ks, lambda c: None, start_telemetry()))
        print("serving", URL); srv.serve_forever(); return

    # --disable-gpu = draw on the CPU. Since the 2026-11-25 kernel + KWin 6.8.3 update, GPU drawing held each touch
    # back until the next one (every button fired one press late); CPU drawing fixed it. It also avoids the GPU
    # freeze seen 2026-11-19 (README "Troubleshooting"). Cost is negligible for this page.
    os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--touch-events=enabled --disable-pinch --overscroll-history-navigation=0 --disable-gpu")
    from PySide6.QtCore import Qt, QUrl, QObject, Signal
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtWidgets import QApplication
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage

    QGuiApplication.setDesktopFileName("sc-ship-panel")    # Wayland app_id, matched by the KWin rule
    app = QApplication(sys.argv)
    app.setApplicationName("sc-ship-panel")

    view = QWebEngineView()
    # named profile = page localStorage (camera page on/off, saved-view dots) survives restarts
    profile = QWebEngineProfile("sc-ship-panel", view)
    view.setPage(QWebEnginePage(profile, view))
    view.setWindowTitle("SC Ship Panel")
    view.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus | Qt.WindowStaysOnTopHint)
    view.setAttribute(Qt.WA_ShowWithoutActivating)
    view.setContextMenuPolicy(Qt.NoContextMenu)
    view.page().setBackgroundColor(Qt.black)

    def place():
        scr = next((s for s in app.screens() if s.name() == SCREEN), None)
        if scr is None:
            print(f"screen {SCREEN} not found ({[s.name() for s in app.screens()]}), using primary", file=sys.stderr)
            scr = app.primaryScreen()
        g = scr.geometry()
        view.setScreen(scr); view.setGeometry(g)
        # page is laid out for 1280x800 logical px; scale to whatever the screen gives us
        view.setZoomFactor(min(g.width() / 1280, g.height() / 800))
        view.showFullScreen()

    class Bridge(QObject):
        cmd = Signal(str)
    bridge = Bridge()
    def on_cmd(c):
        if c == "reload":
            view.reload(); return
        if c == "hide" or (c == "toggle" and view.isVisible()):
            view.hide()
        else:
            place()
    bridge.cmd.connect(on_cmd, Qt.QueuedConnection)

    srv = ThreadingHTTPServer(("127.0.0.1", PORT), make_handler(ks, bridge.cmd.emit, start_telemetry()))
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    view.load(QUrl(URL))
    place()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
