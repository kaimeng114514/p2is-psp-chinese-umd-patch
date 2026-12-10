# -*- coding: utf-8 -*-
"""Build a PSP-compatible PMF: original 0x800 header + new CAVLC MPEG-PS stream."""
import struct, os

SRC = r'D:\ds工作区\p2umd\work\cn_movies\F0141.pmf'
PS  = r'D:\ds工作区\p2umd\work\cavlc\F0141.mpg'
OUT = r'D:\ds工作区\p2umd\work\cavlc\F0141_new.pmf'

orig_size = os.path.getsize(SRC)
with open(SRC, 'rb') as f:
    hdr = bytearray(f.read(0x800))
ps = open(PS, 'rb').read()

print('original size:', orig_size)
print('ps stream size:', len(ps))
print('header magic:', bytes(hdr[0:8]))

# stream offset (BE) and stream size (BE)
hdr[8:12] = struct.pack('>I', 0x800)
hdr[12:16] = struct.pack('>I', len(ps))

out = bytes(hdr) + ps
if len(out) > orig_size:
    print('WARNING: new file larger than original (%d > %d)' % (len(out), orig_size))
else:
    out = out + b'\x00' * (orig_size - len(out))
open(OUT, 'wb').write(out)
print('wrote', OUT, len(out), 'bytes')
print('header now:', out[:16].hex())
