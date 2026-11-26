"""Pull the game's telemetry protobuf schema out of StarCitizen.exe.

Star Citizen embeds the compiled descriptors of its local gRPC telemetry service
(sc.game.telemetry.v1, 127.0.0.1:2942) in the exe. The server has no reflection,
so a client needs them. This finds every serialized FileDescriptorProto named
sc/game/telemetry/*.proto and writes them as one FileDescriptorSet.

Same technique as tools/sc_extract_proto.py in github.com/Sokren/sc-telemetry-deck
(read for reference; written separately here). The exe is only read.

    python3 -I tools/telemetry_schema.py [<StarCitizen.exe>] [-o telemetry.desc]
    python3 -I tools/telemetry_schema.py --show telemetry.desc   # readable summary

Re-run after a game patch: CIG can change the schema.
"""
import argparse
import re
import sys
from pathlib import Path

from google.protobuf import descriptor_pb2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bindings  # noqa: E402  (GAME = the LIVE folder, SC_GAME_DIR overrides)

EXE = Path(bindings.GAME) / "Bin64/StarCitizen.exe"
OUT = Path(__file__).resolve().parent.parent / "telemetry.desc"
KEEP = re.compile(rb"^sc/game/telemetry/")
# FileDescriptorProto field number -> wire type (2 = length-delimited, 0 = varint)
WIRE = {1: 2, 2: 2, 3: 2, 4: 2, 5: 2, 6: 2, 7: 2, 8: 2, 9: 2, 10: 0, 11: 0, 12: 2, 14: 0}


def varint(b, i):
    n = s = 0
    while True:
        if i >= len(b) or s > 63:
            raise ValueError
        c = b[i]; i += 1
        n |= (c & 0x7F) << s
        if not c & 0x80:
            return n, i
        s += 7


def field_ends(b, start):
    """Walk fields while they look like a FileDescriptorProto; return each field's end offset."""
    i, ends, last = start, [], 0
    while i < len(b):
        try:
            tag, j = varint(b, i)
            num, wt = tag >> 3, tag & 7
            if WIRE.get(num) != wt or num < last or (num == 1 and last == 1):
                break
            last = num
            if wt == 0:
                _, j = varint(b, j)
            else:
                n, j = varint(b, j)
                if n > 5_000_000 or j + n > len(b):
                    break
                j += n
        except ValueError:
            break
        i = j
        ends.append(i)
    return ends


def extract(data):
    files = {}
    # a serialized FileDescriptorProto starts with field 1 (name): 0x0A <len> "<path>.proto"
    for m in re.finditer(rb"\x0a([\x01-\x7f])([\w./-]+?\.proto)", data):
        name = m.group(2)
        if len(name) != m.group(1)[0] or not KEEP.search(name):
            continue
        ends = field_ends(data, m.start())
        while ends:  # drop trailing fields until it parses (stray bytes after the real end)
            try:
                fd = descriptor_pb2.FileDescriptorProto.FromString(data[m.start():ends[-1]])
            except Exception:
                ends.pop(); continue
            if (fd.message_type or fd.service) and (fd.name not in files or files[fd.name].ByteSize() < fd.ByteSize()):
                files[fd.name] = fd
            break
    return files


def ordered(files):
    """Dependencies before dependents, as a FileDescriptorSet / descriptor pool needs."""
    out, done = [], set()
    def add(n):
        if n in done or n not in files:
            return
        done.add(n)
        for dep in files[n].dependency:
            add(dep)
        out.append(files[n])
    for n in sorted(files):
        add(n)
    return out


def show(path):
    fds = descriptor_pb2.FileDescriptorSet.FromString(Path(path).read_bytes())
    def msg(m, ind):
        print(f"{ind}message {m.name}")
        for f in m.field:
            t = f.type_name.lstrip(".") or descriptor_pb2.FieldDescriptorProto.Type.Name(f.type)[5:].lower()
            print(f"{ind}  {t} {f.name} = {f.number}")
        for e in m.enum_type:
            print(f"{ind}  enum {e.name}: " + ", ".join(v.name for v in e.value))
        for n in m.nested_type:
            if not n.options.map_entry:
                msg(n, ind + "  ")
    for fd in fds.file:
        print(f"== {fd.name} (package {fd.package}, deps {list(fd.dependency)})")
        for s in fd.service:
            for r in s.method:
                print(f"  rpc {s.name}.{r.name}({r.input_type}) -> {'stream ' if r.server_streaming else ''}{r.output_type}")
        for e in fd.enum_type:
            print(f"  enum {e.name}: " + ", ".join(v.name for v in e.value))
        for m in fd.message_type:
            msg(m, "  ")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("exe", nargs="?", default=str(EXE))
    ap.add_argument("-o", "--out", default=str(OUT))
    ap.add_argument("--show", metavar="DESC")
    a = ap.parse_args()
    if a.show:
        show(a.show); sys.exit()
    files = extract(Path(a.exe).read_bytes())
    if not files:
        sys.exit("no sc/game/telemetry descriptors found in " + a.exe)
    fds = descriptor_pb2.FileDescriptorSet(file=ordered(files))
    Path(a.out).write_bytes(fds.SerializeToString())
    print(f"{len(files)} files -> {a.out}: " + ", ".join(sorted(files)))
