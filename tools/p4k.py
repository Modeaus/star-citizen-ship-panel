"""Minimal Star Citizen Data.p4k reader: list / extract entries (zip64 + zstd)."""
import struct, sys, compression.zstd as zstd

def entries(path):
    f = open(path, 'rb')
    f.seek(0, 2); size = f.tell()
    f.seek(size - 65536 - 22); tail = f.read()
    i = tail.rfind(b'PK\x05\x06')
    # zip64 end-of-central-dir locator just before EOCD
    j = tail.rfind(b'PK\x06\x07', 0, i)
    z64off = struct.unpack('<Q', tail[j+8:j+16])[0]
    f.seek(z64off); z = f.read(56)
    cd_count = struct.unpack('<Q', z[32:40])[0]
    cd_size, cd_off = struct.unpack('<QQ', z[40:56])
    f.seek(cd_off); cd = f.read(cd_size)
    p = 0
    for _ in range(cd_count):
        (sig, _vm, _vn, flags, method, _t, _d, _crc, csize, usize, nlen, xlen, clen,
         _dn, _ia, _ea, loff) = struct.unpack('<IHHHHHHIIIHHHHHII', cd[p:p+46])
        name = cd[p+46:p+46+nlen].decode('utf-8', 'replace')
        extra = cd[p+46+nlen:p+46+nlen+xlen]
        q = 0
        while q + 4 <= len(extra):
            hid, hl = struct.unpack('<HH', extra[q:q+4]); body = extra[q+4:q+4+hl]
            if hid == 1:
                vals = []; k = 0
                for want in (usize, csize, loff):
                    if want == 0xFFFFFFFF:
                        vals.append(struct.unpack('<Q', body[k:k+8])[0]); k += 8
                    else: vals.append(want)
                usize, csize, loff = vals
            q += 4 + hl
        yield dict(name=name, flags=flags, method=method, csize=csize, usize=usize, off=loff, extra=extra)
        p += 46 + nlen + xlen + clen
    f.close()

def read(path, e):
    with open(path, 'rb') as f:
        f.seek(e['off']); h = f.read(30)
        nlen, xlen = struct.unpack('<HH', h[26:30])
        f.seek(e['off'] + 30 + nlen + xlen)
        data = f.read(e['csize'])
    if e['method'] == 0: return data
    if e['method'] == 100: return zstd.decompress(data)
    raise ValueError('method %d' % e['method'])

if __name__ == '__main__':
    p4k, pat = sys.argv[1], sys.argv[2]
    for e in entries(p4k):
        if pat.lower() in e['name'].lower():
            print(e['name'], e['method'], e['csize'], e['usize'], 'flags=%x' % e['flags'], 'xlen=%d' % len(e['extra']))
