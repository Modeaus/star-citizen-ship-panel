"""Stream Deck bottom row while Star Citizen runs: five saved camera views.

Optional, for a Stream Deck (or any macro pad) owner: whatever drives your deck
shows these icons on five keys while the game runs, and each key runs
`deck_cam.py press <key>`. The key numbers in ROW are an example layout.

A press loads the view saved in that numpad slot (hold F4 + numpad N), the
same as a tap on the panel's camera ring. It goes through the panel's backend
when the panel is running; otherwise it sends the keys directly over uinput.
Views are saved in game, or with a long press on the panel's Cam Select page.

    python3 deck_cam.py icons        # (re)draw the five icons
    python3 deck_cam.py press 12     # what key 12 does (Top)
"""
import sys
import urllib.request
from pathlib import Path

# (deck key, numpad slot, name): same slot numbers as the panel's camera ring.
ROW = ((10, 1, "chase"), (11, 3, "gear"), (12, 5, "top"), (13, 8, "nose"), (14, 2, "tail"))
ICONS = Path.home() / "Pictures" / "StreamDeck"
PANEL = "http://127.0.0.1:8099"


def icon(key):
    """Icon path for a deck key, or None if the key isn't a camera key."""
    for k, _, name in ROW:
        if k == key:
            return str(ICONS / f"sc-cam-{name}.png")
    return None


def press(key):
    slot = next(s for k, s, _ in ROW if k == key)
    aid = f"cam_load_{slot}"
    try:
        urllib.request.urlopen(urllib.request.Request(f"{PANEL}/api/press/{aid}", data=b"", method="POST"),
                               timeout=1.5).read()
        return
    except OSError:
        pass  # panel not running: send the keys ourselves
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from actions import ACTIONS
    from keysender import KeySender
    a = ACTIONS[aid]
    KeySender().send(a["keys"], a["mode"], a["ms"])


# ---- icons: side view of a ship (nose right) with the camera's spot and line of sight ----
BLUE, SHIP, BG = (79, 163, 224), (120, 128, 140), (12, 12, 16)
SIZE = 288
# camera position, and the point on the ship it looks at
SHOTS = {
    "chase": ((40, 42), (150, 112)),
    "gear": ((150, 196), (150, 126)),
    "top": ((150, 22), (150, 98)),
    "nose": ((228, 34), (218, 108)),
    "tail": ((70, 34), (80, 108)),
}


def font(size):
    from PIL import ImageFont
    for name in ("DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def draw(name, slot):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (SIZE, SIZE), BG)
    d = ImageDraw.Draw(img)
    # hull: blunt tail left, pointed nose right, small fin and landing struts
    d.polygon([(52, 96), (110, 88), (196, 92), (250, 110), (196, 126), (60, 128), (46, 118)], fill=SHIP)
    d.polygon([(58, 96), (74, 70), (96, 70), (100, 92)], fill=SHIP)
    d.polygon([(150, 92), (176, 80), (204, 96)], fill=(170, 178, 190))
    for x in (90, 190):
        d.line((x, 128, x, 142), fill=SHIP, width=5)
    (cx, cy), (tx, ty) = SHOTS[name]
    # dashed line of sight
    steps = 9
    for i in range(0, steps, 2):
        a, b = i / steps, (i + 1) / steps
        d.line((cx + (tx - cx) * a, cy + (ty - cy) * a, cx + (tx - cx) * b, cy + (ty - cy) * b), fill=BLUE, width=5)
    d.ellipse((cx - 15, cy - 15, cx + 15, cy + 15), fill=BLUE)
    d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=BG)
    d.text((SIZE // 2, 250), name.upper(), font=font(50), fill=BLUE, anchor="mm")
    d.text((SIZE - 14, 206), str(slot), font=font(34), fill=SHIP, anchor="rb")
    return img


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "press" and len(sys.argv) == 3:
        press(int(sys.argv[2]))
    elif cmd == "icons":
        for _, slot, name in ROW:
            out = ICONS / f"sc-cam-{name}.png"
            draw(name, slot).save(out)
            print(out)
    else:
        sys.exit(__doc__)
