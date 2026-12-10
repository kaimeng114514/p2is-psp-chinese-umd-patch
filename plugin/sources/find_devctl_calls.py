# -*- coding: utf-8 -*-
"""Scan retail runtime code for jal targets pointing at IO import stubs."""
import struct

RT = open(r'D:\ds工作区\p2umd\work\retail_seg0.bin', 'rb').read()
BASE_VMA = 0x24
TEXT_END = 0x391C40

# runtime addresses of game import stubs (IoFileMgrForUser): table base 0x08B95C74 observed at runtime
# entries: stub_k = base + 8k + 4
STUB_BASE = 0x08B95C74

names = {0: 'write', 1: 'devctl', 2: 'openAsync', 3: 'read', 4: 'closeAsync'}
targets = {STUB_BASE + 8 * k + 4: names[k] for k in names}

hits = {}
n = len(RT)
for off in range(0, min(n, TEXT_END - BASE_VMA) - 4, 4):
    w = struct.unpack_from('<I', RT, off)[0]
    if (w >> 26) != 0x03:
        continue
    tgt = ((w & 0x03FFFFFF) << 2) | 0x08000000
    # jal target computed from PC: PC high bits = 0x08xxxxxx
    if tgt in targets:
        vma = off + BASE_VMA
        hits.setdefault(targets[tgt], []).append(vma)

for k in names.values():
    lst = hits.get(k, [])
    print('%-12s %d call site(s)' % (k, len(lst)))
    for v in lst[:10]:
        print('   0x%06X' % v)
