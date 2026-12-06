# -*- coding: utf-8 -*-
"""Coarse block diff between JP and CN CPK; dump UTF string table of CpkInfo."""
import os

JP = r"D:\ds工作区\p2umd\cpk\P2PT_ALL_jp.cpk"
CN = r"D:\ds工作区\p2umd\cpk\P2PT_ALL_cn.cpk"
BLK = 1 << 20

a = open(JP, 'rb')
b = open(CN, 'rb')
print('jp size', os.path.getsize(JP), 'cn size', os.path.getsize(CN))
i = 0
same_blocks = 0
total = 0
runs = []
cur = None
while True:
    x = a.read(BLK)
    y = b.read(BLK)
    if not x and not y:
        break
    n = min(len(x), len(y))
    same = x[:n] == y[:n]
    total += 1
    if same:
        same_blocks += 1
    if cur is None or cur[0] != same:
        if cur:
            runs.append(cur)
        cur = [same, i, i]
    else:
        cur[2] = i
    i += 1
if cur:
    runs.append(cur)
print(f'blocks={total} identical={same_blocks} ({same_blocks*100.0/total:.1f}%)')
print('first 40 runs (same/label, startMB, endMB):')
for same, s, e in runs[:40]:
    print('  %-5s %4d .. %4d MB  (%d blocks)' % ('SAME' if same else 'DIFF', s, e, e - s + 1))
a.close(); b.close()

print('\n=== CpkInfo strings ===')
with open(CN, 'rb') as f:
    f.seek(0x10)
    d = f.read(0x2E0)
blob = d[0x161:0x2D0]
parts = blob.split(b'\x00')
off = 0
for p in parts:
    print('  +0x%03X  %s' % (off, p.decode('latin1')))
    off += len(p) + 1
