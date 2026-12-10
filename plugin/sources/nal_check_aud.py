# -*- coding: utf-8 -*-
from collections import defaultdict

def hist(path, label):
    data = open(path, 'rb').read()
    positions = []
    i = 0
    n = len(data)
    while True:
        j = data.find(b'\x00\x00\x01', i)
        if j < 0:
            break
        p = j + 3
        if p < n:
            positions.append(p)
        i = j + 3
    h = defaultdict(int)
    for p in positions:
        h[data[p] & 0x1F] += 1
    names = {1: 'slice', 5: 'IDR', 6: 'SEI', 7: 'SPS', 8: 'PPS', 9: 'AUD', 12: 'filler'}
    print('=== %s: nals=%d' % (label, len(positions)))
    for k in sorted(h):
        print('   type %2d (%-6s): %d' % (k, names.get(k, '?'), h[k]))

hist(r'D:\ds工作区\p2umd\work\cavlc\F0141_aud.h264', 'ours AUD')
