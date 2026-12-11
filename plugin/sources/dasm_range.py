#!/usr/bin/env python3
"""Print disassembly lines whose address is within [lo, hi)."""
import sys

lo = int(sys.argv[1], 16)
hi = int(sys.argv[2], 16)
path = sys.argv[3] if len(sys.argv) > 3 else '/tmp/dis.txt'

lines = open(path, encoding='utf-8', errors='replace').read().splitlines()
out = []
for ln in lines:
    parts = ln.split(':')
    if len(parts) < 2:
        continue
    try:
        a = int(parts[1].strip(), 16)
    except ValueError:
        continue
    if lo <= a < hi:
        out.append(ln)
for ln in out:
    print(ln)
print('--- %d lines ---' % len(out))
