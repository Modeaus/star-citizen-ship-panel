"""Write the panel's custom binds as a Star Citizen control profile.

    python3 bindings.py            -> writes into the game's Controls/Mappings folder
    python3 bindings.py out.xml    -> writes elsewhere
In game: Options > Keybindings > Advanced Controls Customization >
Control Profiles > 'sc-ship-panel'.  It only adds binds for actions that
are unbound by default, so it doesn't change any stock key.
"""
import os, sys, xml.etree.ElementTree as ET
from actions import CUSTOM

# the game's LIVE folder inside its Wine prefix; set SC_GAME_DIR if yours is elsewhere
GAME = os.path.expanduser(os.environ.get("SC_GAME_DIR",
    "~/Games/star-citizen/drive_c/Program Files/Roberts Space Industries/StarCitizen/LIVE"))
DEST = os.path.join(GAME, "user/client/0/controls/mappings/sc-ship-panel.xml")

def build():
    root = ET.Element("ActionMaps", version="1", optionsVersion="2", rebindVersion="2", profileName="sc-ship-panel")
    hdr = ET.SubElement(root, "CustomisationUIHeader", label="sc-ship-panel", description="Touch panel binds", image="")
    devs = ET.SubElement(hdr, "devices")
    ET.SubElement(devs, "keyboard", instance="1"); ET.SubElement(devs, "mouse", instance="1")
    ET.SubElement(root, "modifiers")
    maps = {}
    for amap, action, key in CUSTOM:
        am = maps.get(amap)
        if am is None: am = maps[amap] = ET.SubElement(root, "actionmap", name=amap)
        ET.SubElement(ET.SubElement(am, "action", name=action), "rebind", input="kb1_" + key)
    ET.indent(root)
    return ET.tostring(root, encoding="unicode") + "\n"

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else DEST
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w").write(build())
    print("wrote", out)
