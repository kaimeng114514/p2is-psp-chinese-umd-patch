# -*- coding: utf-8 -*-
"""Correctly parse PSM (0xBF) packets: 01 E0 + 6*u16 + tblen + n + entries."""
import struct

def bf_packets(path, count=3):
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
    for k, (off, pkt) in enumerate(bf_packets(path)):
        payload = pkt[6:]
        if len(payload) < 18:
            print(label, k, 'short'); continue
        psm = payload[2:14]
        fields = struct.unpack('>6H', psm)
        tblen, cnt = struct.unpack('>HH', payload[14:18])
        ent = struct.unpack('>HH', payload[18:22]) if len(payload) >= 22 else None
        print('%s chunk%d @0x%X len=%d' % (label, k, off, len(pkt)))
        print('   fields=%s tblen=%d n=%d first=%s' % (fields, tblen, cnt, ent))
