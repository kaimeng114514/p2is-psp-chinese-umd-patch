#!/usr/bin/env python3
"""Print disassembly lines for an address range from dis.txt."""
import sys

addr = int(sys.argv[1], 16)
count = int(sys.argv[2]) if len(sys.argv) > 2 else 60
path = sys.argv[3] if len(sys.argv) > 3 else '/tmp/dis.txt'

lines = open(path, encoding='utf-8', errors='replace').read().splitlines()
start = None
for i, ln in enumerate(lines):
    parts = ln.split(':')
    if len(parts) >= 2:
        try:
            a = int(parts[1].strip(), 16)
        except ValueError:
            continue
        if a == addr:
            start = i
            break
if start is None:
    print('address not found:', hex(addr))
    sys.exit(1)
for ln in lines[start:start + count]:
    print(ln)
