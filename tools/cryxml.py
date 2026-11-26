"""CryXmlB binary -> xml.etree Element."""
import struct, sys, xml.etree.ElementTree as ET
def parse(b):
    assert b[:8] == b'CryXmlB\x00'
    (_flen, npos, ncnt, apos, acnt, cpos, ccnt, spos, ssz) = struct.unpack('<9I', b[8:44])
    s = b[spos:spos+ssz]
    def st(o): return s[o:s.index(b'\0', o)].decode('utf-8', 'replace')
    attrs = [struct.unpack('<II', b[apos+8*i:apos+8*i+8]) for i in range(acnt)]
    children = struct.unpack('<%dI' % ccnt, b[cpos:cpos+4*ccnt])
    nodes = [struct.unpack('<IIHHiiii', b[npos+28*i:npos+28*i+28]) for i in range(ncnt)]
    els = []
    for (tag, content, na, nc, parent, fa, fc, _r) in nodes:
        e = ET.Element(st(tag), {st(k): st(v) for k, v in attrs[fa:fa+na]})
        t = st(content)
        if t: e.text = t
        els.append(e)
    for i, (tag, content, na, nc, parent, fa, fc, _r) in enumerate(nodes):
        for c in children[fc:fc+nc]: els[i].append(els[c])
    return els[0]
if __name__ == '__main__':
    root = parse(open(sys.argv[1], 'rb').read())
    ET.indent(root); sys.stdout.write(ET.tostring(root, encoding='unicode'))
