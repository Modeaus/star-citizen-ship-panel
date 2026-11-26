"""Send SC-style key combos ("ralt+n", "lalt+np_8", "f5") via a uinput keyboard."""
import threading, time
from evdev import UInput, ecodes as e

MODS = {"lalt": e.KEY_LEFTALT, "ralt": e.KEY_RIGHTALT, "lshift": e.KEY_LEFTSHIFT,
        "rshift": e.KEY_RIGHTSHIFT, "lctrl": e.KEY_LEFTCTRL, "rctrl": e.KEY_RIGHTCTRL}
NAMED = {"backspace": e.KEY_BACKSPACE, "space": e.KEY_SPACE, "enter": e.KEY_ENTER,
         "comma": e.KEY_COMMA, "period": e.KEY_DOT, "tab": e.KEY_TAB,
         "np_add": e.KEY_KPPLUS, "np_subtract": e.KEY_KPMINUS, "np_period": e.KEY_KPDOT,
         "np_multiply": e.KEY_KPASTERISK, "up": e.KEY_UP, "down": e.KEY_DOWN, "left": e.KEY_LEFT,
         "right": e.KEY_RIGHT, "grave": e.KEY_GRAVE, "minus": e.KEY_MINUS, "pgup": e.KEY_PAGEUP, "pgdn": e.KEY_PAGEDOWN, "home": e.KEY_HOME, "end": e.KEY_END}

def code(name):
    name = name.lower()
    if name in MODS: return MODS[name]
    if name in NAMED: return NAMED[name]
    if name.startswith("np_") and name[3:].isdigit(): return getattr(e, "KEY_KP" + name[3:])
    if len(name) == 1 and name.isalnum(): return getattr(e, "KEY_" + name.upper())
    if name.startswith("f") and name[1:].isdigit(): return getattr(e, "KEY_F" + name[1:])
    raise ValueError("unknown key %r" % name)

def split(combo):
    parts = [code(p) for p in combo.split("+")]
    mods = [c for c in parts if c in MODS.values()]
    keys = [c for c in parts if c not in MODS.values()]
    return mods, keys

class KeySender:
    TAP_MS = 60
    # "f4+np_1": every non-modifier key but the last is a held lead (SC's advanced-camera F4).
    # Held longer than SC's tap window so the lead key's own tap action (F4 = cycle view) won't fire.
    LEAD_S = 0.35
    def __init__(self):
        caps = set(MODS.values()) | set(NAMED.values())
        caps |= {getattr(e, "KEY_" + c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}
        caps |= {getattr(e, "KEY_F%d" % i) for i in range(1, 13)}
        caps |= {getattr(e, "KEY_KP%d" % i) for i in range(10)}
        self.ui = UInput({e.EV_KEY: sorted(caps)}, name="sc-ship-panel-kbd")
        self.lock = threading.Lock()
        self.held = {}
        time.sleep(0.3)  # let the compositor pick up the new device

    def _w(self, c, v):
        self.ui.write(e.EV_KEY, c, v); self.ui.syn()

    def _down(self, mods, keys):
        for m in mods: self._w(m, 1)
        if mods: time.sleep(0.03)
        for k in keys[:-1]: self._w(k, 1)
        if len(keys) > 1: time.sleep(self.LEAD_S)
        self._w(keys[-1], 1)

    def _up(self, mods, keys):
        self._w(keys[-1], 0)
        if len(keys) > 1: time.sleep(0.03)
        for k in reversed(keys[:-1]): self._w(k, 0)
        if mods: time.sleep(0.03)
        for m in reversed(mods): self._w(m, 0)

    def _press(self, combo, ms):
        mods, keys = split(combo)
        self._down(mods, keys)
        time.sleep(ms / 1000)
        self._up(mods, keys)

    def down(self, combo):
        """Press and keep holding (touch-and-hold buttons); release with up()."""
        with self.lock:
            if combo in self.held: return
            self.held[combo] = split(combo)
            self._down(*self.held[combo])

    def up(self, combo):
        with self.lock:
            mk = self.held.pop(combo, None)
            if mk: self._up(*mk)

    def type_text(self, text):
        """Type plain text (lowercase letters, digits, space, underscore) on a US layout."""
        with self.lock:
            for ch in text:
                if ch == "_": self._press("lshift+minus", 25)
                elif ch == " ": self._press("space", 25)
                else: self._press(ch, 25)
                time.sleep(0.02)

    def console(self, command):
        """Open SC's console (`), type a command, Enter, close it."""
        with self.lock:
            self._press("grave", self.TAP_MS)
        time.sleep(0.4)
        self.type_text(command)
        time.sleep(0.1)
        with self.lock:
            self._press("enter", self.TAP_MS)
        time.sleep(0.3)
        with self.lock:
            self._press("grave", self.TAP_MS)

    def send(self, combo, mode="tap", ms=None):
        with self.lock:
            if mode == "hold":
                self._press(combo, ms or 400)
            elif mode == "double":
                self._press(combo, self.TAP_MS); time.sleep(0.08); self._press(combo, self.TAP_MS)
            else:
                self._press(combo, ms or self.TAP_MS)
