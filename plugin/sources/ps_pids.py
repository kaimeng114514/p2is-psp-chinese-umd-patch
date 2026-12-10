# -*- coding: utf-8 -*-
"""PID histogram of PMF PS stream."""
import struct
from collections import defaultdict

SRC = r'D:\ds工作区\p2umd\work\cn_movies\F0141.pmf'
data = open(SRC, 'rb').read()
ps = data[0x800:]
n = len(ps)
i = 0
hist = defaultdict(lambda: [0, 0])  # pid -> [pkts, bytes]
resync = 0
while i + 4 <= n:
    if ps[i:i+3] == b'\x00\x00\x01' and ps[i+3] == 0xBA:
        if i + 14 > n:
            break
        stuff = ps[i+13] & 0x07
        i += 14 + stuff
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
        i += total
        continue
    j = ps.find(b'\x00\x00\x01', i + 1)
    if j < 0:
        break
    resync += j - i
    i = j

for pid in sorted(hist):
    p, b = hist[pid]
    print('pid 0x%02X: pkts=%7d bytes=%10d' % (pid, p, b))
print('resync bytes:', resync)
