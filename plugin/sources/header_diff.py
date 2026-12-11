# -*- coding: utf-8 -*-
"""Compare PMF header uint32 fields across different JP movies to find size-related fields."""
import struct

MOVIES = [
    ('F0141', 44898304, 2880),
    ('F0142', 52807680, 5216),
    ('F0146', 6952960, 669),
    ('F0154', 38924288, 3652),
]

rows = {}
for name, size, frames in MOVIES:
    d = open(r'D:\ds工作区\p2umd\work\jp_movies\%s.pmf' % name, 'rb').read(0x200)
    rows[name] = d

offs = range(0, 0x100, 4)
print('%-6s %10s %10s %10s %10s   changed?' % ('off', 'F0141', 'F0142', 'F0146', 'F0154'))
for off in offs:
    vals = [struct.unpack('>I', rows[n][off:off+4])[0] for n, _, _ in MOVIES]
    if len(set(vals)) > 1 and all(v != 0 for v in vals):
        print('0x%03X  %10d %10d %10d %10d  YES' % (off, *vals))

print()
print('full header hex of F0141 0x50..0xA4:')
print(rows['F0141'][0x50:0xA4].hex())
print('full header hex of F0146 0x50..0xA4:')
print(rows['F0146'][0x50:0xA4].hex())
