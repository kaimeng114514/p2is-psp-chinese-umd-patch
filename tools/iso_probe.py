# -*- coding: utf-8 -*-
"""Probe an ISO9660 (PSP game) image: volume info, full file tree, LBA/size, and CPK/ELF magic scan."""
import struct, sys, os, io

def le32(b, o):
    return struct.unpack('<I', b[o:o+4])[0]

def both32(b, o):
    a = le32(b, o); c = struct.unpack('>I', b[o+4:o+8])[0]
    return a if a == c else ('MISMATCH', a, c)

def parse_dr(d):
    """Parse a directory record at offset 0 of d. Return dict or None."""
    if len(d) < 34 or d[0] == 0:
        return None
    l = d[0]
    if len(d) < l:
        return None
    ext = le32(d, 2)
    size = le32(d, 10)
    flags = d[25]
    nlen = d[32]
    name = bytes(d[33:33+nlen])
    return dict(extent=ext, size=size, flags=flags, name=name, length=l)

def read_sector(f, n, count=1):
    f.seek(n * 2048)
    return f.read(2048 * count)

def walk(f, extent, size, prefix, out, depth=0):
    data = b''
    # directories may span multiple sectors; size is bytes
    f.seek(extent * 2048)
    data = f.read(size)
    off = 0
    while off < len(data):
        l = data[off]
        if l == 0:
            off = ((off // 2048) + 1) * 2048
            if off >= len(data):
                break
            continue
        d = data[off:off+l]
        if len(d) < 34:
            break
        rec = parse_dr(d)
        if not rec:
            off += max(l, 1)
            continue
        nm = rec['name']
        if nm in (b'\x00', b'\x01'):
            off += l
            continue
        # Rock Ridge / Joliet not handled; names are raw
        name = nm.decode('ascii', 'replace')
        # strip version suffix ;1
        base = name.split(';')[0].rstrip('.')
        full = prefix + base
        if rec['flags'] & 2:
            out.append((full, 'DIR', rec['extent'], rec['size']))
            if depth < 8:
                walk(f, rec['extent'], rec['size'], full + '/', out, depth + 1)
        else:
            out.append((full, 'FILE', rec['extent'], rec['size']))
        off += l

def main(path):
    total = os.path.getsize(path)
    f = open(path, 'rb')
    print('file:', path)
    print('size:', total, 'sectors:', total // 2048, 'rem:', total % 2048)
    pvd = read_sector(f, 16)
    print('sector16 id:', pvd[1:6])
    if pvd[1:6] != b'CD001':
        # search for PVD
        found = None
        for s in range(16, 40):
            pvd = read_sector(f, s)
            if pvd[1:6] == b'CD001':
                found = s; break
        print('PVD search ->', found)
        if found is None:
            return
    print('volume space size(raw 80):', le32(pvd, 80), 'BE:', struct.unpack('>I', pvd[84:88])[0])
    print('volume id:', pvd[40:72].decode('ascii', 'replace'))
    print('system id:', pvd[8:40].decode('ascii', 'replace'))
    print('volume set size:', le32(pvd, 120), 'volume seq:', le32(pvd, 124))
    print('logical block size:', le32(pvd, 128))
    root = pvd[156:156+34]
    r = parse_dr(root)
    print('root extent/size:', r['extent'], r['size'])
    out = []
    walk(f, r['extent'], r['size'], '/', out)
    for name, kind, ext, size in out:
        print(f'{kind:4s} lba={ext:9d} off=0x{ext*2048:010X} size={size:12d}  {name}')
    # magic scans in first 4MB and around
    f.seek(0)
    head = f.read(0x400000)
    for magic in (b'CPK ', b'P2PT', b'PSAR', b'\x7fELF'):
        idx = 0
        hits = []
        while True:
            i = head.find(magic, idx)
            if i < 0 or len(hits) > 8:
                break
            hits.append(hex(i)); idx = i + 1
        print('scan first 4MB', magic, hits)
    f.close()

if __name__ == '__main__':
    main(sys.argv[1])
