# -*- coding: utf-8 -*-
"""Dump first two PSM (0xBF) packets from JP and our PMF."""
import struct

def first_bf(path, count=2):
    d = open(path, 'rb').read()[0x800:]
    n = len(d)
    i = 0
    out = []
    while i + 4 <= n:
        if d[i:i+3] == b'\x00\x00\x01' and d[i+3] == 0xBA:
            i += 14 + (d[i+13] & 7)
            continue
        if d[i:i+3] == b'\x00\x00\x01':
            pid = d[i+3]
            plen = struct.unpack_from('>H', d, i+4)[0]
            t = 6 + plen
            if i + t > n:
                t = n - i
            if pid == 0xBF:
                out.append((i, d[i:i+t]))
                if len(out) >= count:
                    break
            i += t
            continue
        j = d.find(b'\x00\x00\x01', i + 1)
        if j < 0:
            break
        i = j
    return out

for path, label in ((r'D:\ds工作区\p2umd\work\jp_movies_F0141.pmf', 'JP'),
                    (r'D:\ds工作区\p2umd\work\cavlc\final\F0141.pmf', 'OURS')):
    for k, (off, pkt) in enumerate(first_bf(path)):
        body = pkt[9:]  # skip PES header (6) + flags/len (3)
        print('=== %s chunk %d @0x%X len=%d' % (label, k, off, len(pkt)))
        print('  header: %s' % pkt[:9].hex())
        if len(body) >= 14:
            fields = struct.unpack('>6H', body[2:14])
            print('  six u16: %s' % (fields,))
            tblen = struct.unpack('>H', body[14:16])[0] if len(body) >= 16 else -1
            cnt = struct.unpack('>H', body[16:18])[0] if len(body) >= 18 else -1
            print('  tblen=%d count=%d' % (tblen, cnt))
            ent = []
            p = 18
            for _ in range(min(cnt, 6)):
                if p + 4 > len(body):
                    break
                fl, sz = struct.unpack('>HH', body[p:p+4])
                ent.append((hex(fl), sz))
                p += 4
            print('  first entries: %s' % (ent,))
        else:
            print('  body too short:', body[:20].hex())
