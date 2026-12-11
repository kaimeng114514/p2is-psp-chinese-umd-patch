# -*- coding: utf-8 -*-
JP = r'D:\ds工作区\p2umd\work\cavlc\F0141_jp_ff.h264'
data = open(JP, 'rb').read()
starts = []
i = 0
n = len(data)
while True:
    j = data.find(b'\x00\x00\x01', i)
    if j < 0:
        break
    starts.append(j)
    i = j + 3
print('nals:', len(starts))
from collections import Counter
c = Counter()
for k, s in enumerate(starts):
    t = data[s+3] & 0x1F
    c[t] += 1
    if k < 25:
        e = starts[k+1] if k + 1 < len(starts) else n
        print('  nal %4d type %2d size %6d' % (k, t, e - s))
print('types:', dict(c))
