# -*- coding: utf-8 -*-
"""Payload size distribution of video PES packets in JP PMF."""
import struct
from collections import Counter

def dist(path, label):
    data = open(path, 'rb').read()[0x800:]
    n = len(data)
    i = 0
    c = Counter()
    while i + 4 <= n:
        if data[i:i+3] == b'\x00\x00\x01' and data[i+3] == 0xBA:
            if i + 14 > n:
                break
            i += 14 + (data[i+13] & 0x07)
            continue
        if data[i:i+3] == b'\x00\x00\x01':
            pid = data[i+3]
            plen = struct.unpack_from('>H', data, i+4)[0]
            total = 6 + plen
            if i + total > n:
                total = n - i
            pkt = data[i:i+total]
            if pid == 0xE0 and len(pkt) >= 9:
                opts = pkt[8]
                payload = len(pkt) - 9 - opts
                c[payload] += 1
            i += total
            continue
        j = data.find(b'\x00\x00\x01', i + 1)
        if j < 0:
            break
        i = j
    print('===', label, 'distinct payload sizes:', len(c))
    for size, cnt in c.most_common(10):
        print('   payload %6d: %d packets' % (size, cnt))

dist(r'D:\ds工作区\p2umd\work\jp_movies_F0141.pmf', 'JP')
dist(r'D:\ds工作区\p2umd\work\cavlc\F0141_remux8.pmf', 'OURS8')
