"""Bring a saved SC bind set up to the current game version and install it.

usage: python3 -I tools/migrate_binds.py SOURCE.xml [--write]

SOURCE is a Profiles/default/actionmaps.xml or a layout_*_exported.xml backup.
- Checks every bound action against tools/defaultProfile.xml (re-extract it after a patch, see README).
- Applies RENAMES below for actions SC has moved/merged; reports anything still unknown.
- Merges the touch panel's custom binds (actions.CUSTOM via bindings.py's map) in.
- Without --write: report only. With --write: backs up the game's user/client/0 to
  ~/.local/share/sc-ship-panel/backups/<timestamp>, then writes
    Profiles/default/actionmaps.xml            (live binds the game loads)
    controls/mappings/layout_<you>_exported.xml     (same set, importable in game)
"""
import copy, getpass, os, shutil, sys, time, xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import bindings  # noqa: E402  (GAME path + panel profile)

USER = os.path.join(bindings.GAME, "user/client/0")
DEFAULT = os.path.join(HERE, "defaultProfile.xml")
PROFILE = os.environ.get("SC_BIND_PROFILE") or getpass.getuser()   # name of the exported layout file

# (old_map, old_action) -> (new_map, new_action). 4.10: docking mode + invoke docking were merged
# into a single tap "request docking"; hold-to-dock is now the auto-land hold.
RENAMES = {
    ("spaceship_docking", "v_toggle_docking_mode"): ("spaceship_docking", "v_toggle_docking_request"),
    ("spaceship_docking", "v_invoke_docking"): ("spaceship_movement", "v_autoland"),
    ("spaceship_movement", "v_toggle_docking_request"): ("spaceship_docking", "v_toggle_docking_request"),
}


def known_actions():
    r = ET.parse(DEFAULT).getroot()
    return {(am.get("name"), a.get("name")) for am in r.iter("actionmap") for a in am.findall("action")}


def live_keyboard_product():
    p = os.path.join(USER, "Profiles/default/actionmaps.xml")
    if os.path.exists(p):
        for o in ET.parse(p).getroot().iter("options"):
            if o.get("type") == "keyboard" and o.get("Product"):
                return o.get("Product")
    return None


def main():
    src, write = sys.argv[1], "--write" in sys.argv
    root = ET.parse(src).getroot()
    prof = root.find("ActionProfiles") if root.find("ActionProfiles") is not None else root
    known = known_actions()

    # collect binds: (map, action) -> [rebind elements]
    binds, order = {}, []
    for am in prof.findall("actionmap"):
        for a in am.findall("action"):
            k = (am.get("name"), a.get("name"))
            if k not in binds:
                order.append(k)
                binds[k] = []
            binds[k] += [copy.deepcopy(r) for r in a.findall("rebind")]

    out, notes = {}, []
    for k in order:
        nk = k
        if k not in known and k in RENAMES:
            nk = RENAMES[k]
            real = [r.get("input") for r in binds[k] if not r.get("input", "").endswith("_ ")]
            notes.append("moved  %s/%s -> %s/%s  %s" % (k + nk + (real,)))
        if nk not in known:
            notes.append("DROPPED (no longer in game) %s/%s  %s" % (k + ([r.get("input") for r in binds[k]],)))
            continue
        if nk in out:  # target already bound (e.g. cleared autoland): real input wins over a clear
            real = [r for r in binds[k] if not r.get("input", "").endswith("_ ")]
            if real:
                out[nk] = real
        else:
            out[nk] = binds[k]

    # panel binds (keyboard); refuse to overwrite a real keyboard bind of the user's
    panel = ET.parse(bindings.DEST).getroot() if os.path.exists(bindings.DEST) else None
    if panel is not None:
        used_kb = {r.get("input") for rs in out.values() for r in rs if r.get("input", "").startswith("kb1_")}
        n = 0
        for am in panel.iter("actionmap"):
            for a in am.findall("action"):
                k = (am.get("name"), a.get("name"))
                for r in a.findall("rebind"):
                    if r.get("input") in used_kb:
                        notes.append("PANEL CONFLICT %s on %s/%s - skipped" % ((r.get("input"),) + k))
                        continue
                    rs = [x for x in out.get(k, []) if not x.get("input", "").startswith("kb1_")]
                    out[k] = rs + [copy.deepcopy(r)]
                    n += 1
        notes.append("merged %d panel binds" % n)

    for line in notes:
        print(line)
    print("actions bound: %d" % len(out))
    if not write:
        return

    # header pieces from the source
    devopts = [copy.deepcopy(e) for e in prof if e.tag in ("deviceoptions", "options")]
    kb = live_keyboard_product()
    for e in devopts:
        if e.tag == "options" and e.get("type") == "keyboard" and kb:
            e.set("Product", kb)

    def body(parent):
        for e in devopts:
            parent.append(copy.deepcopy(e))
        ET.SubElement(parent, "modifiers")
        maps = {}
        for (m, a), rs in out.items():
            am = maps.get(m)
            if am is None:
                am = maps[m] = ET.SubElement(parent, "actionmap", name=m)
            act = ET.SubElement(am, "action", name=a)
            for r in rs:
                act.append(r)

    live = ET.Element("ActionMaps")
    body(ET.SubElement(live, "ActionProfiles", version="1", optionsVersion="2", rebindVersion="2", profileName="default"))

    exp = ET.Element("ActionMaps", version="1", optionsVersion="2", rebindVersion="2", profileName=PROFILE)
    hdr = ET.SubElement(exp, "CustomisationUIHeader", label=PROFILE, description="migrated by sc-ship-panel", image="")
    devs = ET.SubElement(hdr, "devices")
    for t, i in (("keyboard", "1"), ("mouse", "1"), ("gamepad", "1"), ("joystick", "1"), ("joystick", "2")):
        ET.SubElement(devs, t, instance=i)
    body(exp)

    bak = os.path.expanduser("~/.local/share/sc-ship-panel/backups/" + time.strftime("%Y%m%d-%H%M%S"))
    shutil.copytree(USER, bak)
    print("backup:", bak)
    for tree, path in ((live, "Profiles/default/actionmaps.xml"),
                       (exp, "controls/mappings/layout_%s_exported.xml" % PROFILE)):
        ET.indent(tree, " ")
        p = os.path.join(USER, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        ET.ElementTree(tree).write(p, encoding="unicode")
        print("wrote", p)


if __name__ == "__main__":
    main()
