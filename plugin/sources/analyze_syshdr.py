# -*- coding: utf-8 -*-
"""Locate system headers (0xBB) and chunk headers (0xBF) in JP PMF."""
import struct

for path, label in ((r'D:\ds工作区\p2umd\work\jp_movies_F0141.pmf', 'JP'),
                    (r'D:\ds工作区\p2umd\work\cavlc\final\F0141.pmf', 'OURS')):
    d = open(path, 'rb').read()[0x800:]
    n = len(d)
    i = 0
    sys_offs = []
    bf_offs = []
    while i + 4 <= n:
        if d[i:i+3] == b'\x00\x00\x01' and d[i+3] == 0xBA:
            if i + 14 > n:
                break
            i += 14 + (d[i+13] & 0x07)
            continue
        if d[i:i+3] == b'\x00\x00\x01':
            pid = d[i+3]
            plen = struct.unpack_from('>H', d, i+4)[0]
            t = 6 + plen
            if i + t > n:
                t = n - i
            if pid == 0xBB:
                sys_offs.append(i)
            if pid == 0xBF:
                bf_offs.append(i)
            i += t
            continue
        j = d.find(b'\x00\x00\x01', i + 1)
        if j < 0:
            break
        i = j
    print('=== %s: sys=%d bf=%d' % (label, len(sys_offs), len(bf_offs)))
    print('  sys offset % 2048:', [o % 2048 for o in sys_offs[:6]])
    print('  bf  offset % 2048:', [o % 2048 for o in bf_offs[:6]])
    # relation: for first few chunks, where is BB relative to BF?
    for k in range(min(4, len(bf_offs))):
        bf = bf_offs[k]
        prev = [o for o in sys_offs if o < bf]
        print('   chunk %d: bf@%d(%%2048=%d) nearest sys before: %s' %
              (k, bf, bf % 2048, (prev[-1] if prev else None)))
