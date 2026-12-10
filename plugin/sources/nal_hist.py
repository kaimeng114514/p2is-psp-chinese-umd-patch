# -*- coding: utf-8 -*-
"""NAL unit histogram for Annex-B H.264 streams."""
import sys
from collections import defaultdict

def hist(path, label):
    data = open(path, 'rb').read()
    # find start codes
    positions = []
    i = 0
    n = len(data)
    while True:
        j = data.find(b'\x00\x00\x01', i)
        if j < 0:
            break
        pts = j + 3
        # skip 4-byte start code prefix offset
        if pts < n:
            positions.append(pts)
        i = j + 3
    h = defaultdict(int)
    total = 0
    for k in range(len(positions)):
        p = positions[k]
        ec = data[p]
        nal_type = ec & 0x1F
        h[nal_type] += 1
        total += 1
    names = {1: 'slice', 5: 'IDR', 6: 'SEI', 7: 'SPS', 8: 'PPS', 9: 'AUD', 12: 'filler'}
    print('=== %s: nals=%d' % (label, total))
    for k in sorted(h):
        print('   type %2d (%-6s): %d' % (k, names.get(k, '?'), h[k]))

hist(r'D:\ds工作区\p2umd\work\cavlc\F0141_jp.h264', 'JP')
hist(r'D:\ds工作区\p2umd\work\cavlc\F0141_main.h264', 'ours(main/cabac)')
