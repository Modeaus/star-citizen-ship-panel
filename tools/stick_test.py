#!/usr/bin/env python3
"""Live raw-HID tester for VKB sticks: shows every button number (all 128, incl. shifted ones), hats and axes.

Reads /dev/hidraw* directly - the same data Wine uses with winebus EnableHidraw - so it sees buttons
past the ~80 that the Linux joystick layer (jstest/evtest) exposes. Needs read access to the hidraw nodes
(udev rule 70-vkb-hidraw.rules). Ctrl+C to quit.

usage: stick_test.py [--vid 231d] [--axes]     (--axes also logs axis movement)
"""
import glob, os, select, sys, time

VID = sys.argv[sys.argv.index("--vid") + 1].lower() if "--vid" in sys.argv else "231d"
SHOW_AXES = "--axes" in sys.argv
AXIS_NAMES = {0x30: "X", 0x31: "Y", 0x32: "Z", 0x33: "Rx", 0x34: "Ry", 0x35: "Rz", 0x36: "Slider", 0x37: "Dial", 0x39: "Hat"}


def parse_descriptor(d):
    """Return {report_id: [field]} where field = dict(page, usages, off, size, count, var, const, lmin, lmax)."""
    g = dict(page=0, lmin=0, lmax=0, size=0, count=0, rid=0)
    stack, local, reports, bitpos = [], dict(usages=[], umin=None, umax=None), {}, {}
    i = 0
    while i < len(d):
        b = d[i]
        if b == 0xFE:  # long item
            i += 3 + d[i + 1]; continue
        sz = (0, 1, 2, 4)[b & 3]; typ = (b >> 2) & 3; tag = b >> 4
        raw = int.from_bytes(d[i + 1:i + 1 + sz], "little")
        sval = raw - (1 << (8 * sz)) if sz and raw >> (8 * sz - 1) else raw
        i += 1 + sz
        if typ == 1:  # global
            if tag == 0: g["page"] = raw
            elif tag == 1: g["lmin"] = sval
            elif tag == 2: g["lmax"] = sval if g["lmin"] < 0 else raw
            elif tag == 7: g["size"] = raw
            elif tag == 8: g["rid"] = raw
            elif tag == 9: g["count"] = raw
            elif tag == 10: stack.append(dict(g))
            elif tag == 11: g = stack.pop()
        elif typ == 2:  # local
            if tag == 0: local["usages"].append(raw if sz < 4 else raw & 0xFFFF)
            elif tag == 1: local["umin"] = raw
            elif tag == 2: local["umax"] = raw
        elif typ == 0:  # main
            if tag == 8:  # Input
                us = list(local["usages"])
                if local["umin"] is not None:
                    us += list(range(local["umin"], local["umax"] + 1))
                rid = g["rid"]
                off = bitpos.get(rid, 8 if rid else 0)
                reports.setdefault(rid, []).append(dict(page=g["page"], usages=us, off=off, size=g["size"],
                    count=g["count"], var=bool(raw & 2), const=bool(raw & 1), lmin=g["lmin"], lmax=g["lmax"]))
                bitpos[rid] = off + g["size"] * g["count"]
            local = dict(usages=[], umin=None, umax=None)
    return reports


def bits(data, off, size):
    v = int.from_bytes(data, "little") >> off
    return v & ((1 << size) - 1)


def decode(fields, data):
    btn, axes = set(), {}
    for f in fields:
        if f["const"] or not f["usages"]:
            continue
        for k in range(f["count"]):
            v = bits(data, f["off"] + k * f["size"], f["size"])
            if f["lmin"] < 0 and v >> (f["size"] - 1):
                v -= 1 << f["size"]
            u = f["usages"][min(k, len(f["usages"]) - 1)]
            if f["page"] == 0x09:
                if f["var"] and v: btn.add(u)
                elif not f["var"] and v: btn.add(v)
            elif f["page"] == 0x01:
                axes[AXIS_NAMES.get(u, "0x%02x" % u)] = (v, f["lmin"], f["lmax"])
    return btn, axes


def find():
    devs = []
    for node in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        ue = open(node + "/device/uevent").read()
        hid_id = [l for l in ue.splitlines() if l.startswith("HID_ID=")]
        name = [l.split("=", 1)[1] for l in ue.splitlines() if l.startswith("HID_NAME=")]
        if hid_id and hid_id[0].split(":")[1][-4:].lower() == VID:
            desc = open(node + "/device/report_descriptor", "rb").read()
            reps = parse_descriptor(desc)
            if any(f["page"] == 0x09 for fs in reps.values() for f in fs):
                nm = name[0] if name else node
                short = "L" if nm.rstrip().endswith(" L") else "R" if nm.rstrip().endswith(" R") else nm
                devs.append(("/dev/" + os.path.basename(node), short, nm.strip(), reps))
    return devs


def main():
    devs = find()
    if not devs:
        sys.exit("No VKB (vid %s) hidraw devices found." % VID)
    fds = {}
    for path, short, name, reps in devs:
        nb = sum(len(f["usages"]) for fs in reps.values() for f in fs if f["page"] == 0x09)
        try:
            fds[os.open(path, os.O_RDONLY | os.O_NONBLOCK)] = (short, reps)
            print("%-2s %s  %s  (%d buttons in descriptor)" % (short, path, name, nb))
        except PermissionError:
            print("%-2s %s  NO ACCESS - install 70-vkb-hidraw.rules (see README)" % (short, path))
    if not fds:
        sys.exit(1)
    print("Press buttons (Ctrl+C to quit). SC names: L = js1_buttonN, R = js2_buttonN\n")
    state, last_axis_print = {}, {}
    try:
        while True:
            for fd in select.select(list(fds), [], [], 1)[0]:
                short, reps = fds[fd]
                data = os.read(fd, 256)
                rid = data[0] if 0 not in reps else 0
                if rid not in reps:
                    continue
                btn, axes = decode(reps[rid], data)
                prev_b, prev_a = state.get((fd, rid), (set(), {}))
                ts = time.strftime("%H:%M:%S")
                for b in sorted(btn - prev_b):
                    print("%s  %s  button %3d  DOWN" % (ts, short, b))
                for b in sorted(prev_b - btn):
                    print("%s  %s  button %3d  up" % (ts, short, b))
                for a, (v, lo, hi) in axes.items():
                    pv = prev_a.get(a, (None,))[0]
                    if a == "Hat":
                        if v != pv:
                            dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
                            print("%s  %s  hat %s" % (ts, short, dirs[v - lo] if lo <= v <= lo + 7 else "centre"))
                    elif SHOW_AXES and pv is not None and abs(v - pv) > (hi - lo) * 0.02:
                        k = (fd, a)
                        if time.time() - last_axis_print.get(k, 0) > 0.15:
                            last_axis_print[k] = time.time()
                            pct = (v - lo) * 100 // max(1, hi - lo)
                            print("%s  %s  axis %-6s %3d%%" % (ts, short, a, pct))
                state[(fd, rid)] = (btn, axes)
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
