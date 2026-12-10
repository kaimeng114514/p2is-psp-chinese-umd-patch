# -*- coding: utf-8 -*-
"""Analyze PS structure of both JP and CN movies."""
import struct
from collections import defaultdict

def analyze(path, label):
    data = open(path, 'rb').read()
    ps = data[0x800:]
    n = len(ps)
    i = 0
    hist = defaultdict(lambda: [0, 0])
    pack_bytes = 0
    pack_sizes = defaultdict(int)
    pes_pts = defaultdict(list)
    while i + 4 <= n:
        if ps[i:i+3] == b'\x00\x00\x01' and ps[i+3] == 0xBA:
            if i + 14 > n:
                break
            stuff = ps[i+13] & 0x07
            ln = 14 + stuff
            pack_sizes[ln] += 1
            pack_bytes += ln
            i += ln
            continue
        if ps[i:i+3] == b'\x00\x00\x01':
            pid = ps[i+3]
            if i + 6 > n:
                break
            plen = struct.unpack_from('>H', ps, i+4)[0]
            total = 6 + plen
            if i + total > n:
                total = n - i
            hist[pid][0] += 1
            hist[pid][1] += total
            if pid in (0xE0, 0xBD) and len(ps[i:i+total]) >= 14 and (ps[i+7] & 0x80):
                b = ps[i+9:i+14]
                pts = (((b[0] >> 1) & 0x07) << 30) | (b[1] << 22) | (((b[2] >> 1) & 0x7F) << 15) | (b[3] << 7) | (b[4] >> 1)
                pes_pts[pid].append(pts)
            i += total
            continue
        j = ps.find(b'\x00\x00\x01', i + 1)
        if j < 0:
            break
        i = j
    print('=== %s: ps=%d packbytes=%d' % (label, n, pack_bytes))
    print('  pack header sizes:', dict(pack_sizes))
    for pid in sorted(hist):
        print('  pid 0x%02X pkts=%6d bytes=%9d' % (pid, hist[pid][0], hist[pid][1]))
    for pid in (0xE0, 0xBD):
        lst = pes_pts[pid]
        if lst:
            print('  pid 0x%02X pts: first=%d last=%d count=%d' % (pid, lst[0], lst[-1], len(lst)))

analyze(r'D:\ds工作区\p2umd\work\jp_movies_F0141.pmf', 'JP')
analyze(r'D:\ds工作区\p2umd\work\cn_movies\F0141.pmf', 'CN')
