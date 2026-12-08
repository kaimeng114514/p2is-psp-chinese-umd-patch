# -*- coding: utf-8 -*-
"""Generate full .data transplant patch (CN static data -> retail runtime)."""
import struct, io

WORK = r'D:\ds工作区\p2umd\work'
st = open(WORK + r'\state_menu_out\state_menu', 'rb').read()
d = open(WORK + r'\iso_eboot.bin', 'rb').read()
r = open(WORK + r'\retail_seg1.bin', 'rb').read()

DELTA = 0x800048
BASE = 0x08800000
TEXT = 0x08804000
VMA0 = 0x416080
FO0 = 0x416140
END = 0x4B6F6C

# relocation offsets within .data
shoff = struct.unpack_from('<I', d, 32)[0]
shent = struct.unpack_from('<H', d, 46)[0]
shnum = struct.unpack_from('<H', d, 48)[0]
shstr = struct.unpack_from('<H', d, 50)[0]
def sh(i): return struct.unpack_from('<IIIIIIIIII', d, shoff + i * shent)
def nm(i):
    s = sh(i); o = sh(shstr)[4]
    return d[o + s[0]:].split(b'\x00', 1)[0].decode('latin1')
rel = set()
for i in range(shnum):
    if nm(i) == '.rel.data':
        s = sh(i)
        for k in range(s[5] // 8):
            ro, ri = struct.unpack_from('<II', d, s[4] + k * 8)
            rel.add(ro)

# find differing 16-byte blocks
lo, hi = VMA0, END
flags = []
for vma in range(lo, hi - 16, 16):
    off = vma - VMA0
    cn = st[(TEXT + vma - BASE) + DELTA:(TEXT + vma - BASE) + DELTA + 16]
    rl = r[off:off + 16]
    flags.append(cn != rl)
runs = []
s = None
for i, f in enumerate(flags):
    vma = lo + i * 16
    if f and s is None: s = vma
    elif not f and s is not None: runs.append((s, vma)); s = None
if s is not None: runs.append((s, hi))
merged = []
for a, b in runs:
    if merged and a - merged[-1][1] <= 64: merged[-1] = (merged[-1][0], b)
    else: merged.append((a, b))

# build blob: precomputed runtime bytes
blob = bytearray()
table = []
for a, b in merged:
    start = len(blob)
    for vma in range(a, b, 4):
        off = vma - VMA0
        fv = struct.unpack_from('<I', d, FO0 + off)[0]
        val = (fv + TEXT) & 0xFFFFFFFF if off in rel else fv
        blob += struct.pack('<I', val)
    table.append((a, b - a, start))

print('runs', len(table), 'blob', len(blob))
with io.open(r'D:\ds工作区\p2umd\plugin\cn_data_full.h', 'w', encoding='utf-8', newline='\n') as f:
    f.write('#ifndef P2CN_DATA_FULL_H\n#define P2CN_DATA_FULL_H\n')
    f.write('#define CN_DATA_RUNS %d\n#define CN_DATA_BLOB_SIZE %d\n' % (len(table), len(blob)))
    f.write('static const unsigned int cn_data_run[CN_DATA_RUNS][3] = {\n')
    for a, ln, off in table:
        f.write('\t{0x%X, 0x%X, 0x%X},\n' % (a, ln, off))
    f.write('};\nstatic const unsigned char cn_data_blob[CN_DATA_BLOB_SIZE] = {\n')
    for i in range(0, len(blob), 16):
        f.write('\t' + ','.join('0x%02X' % x for x in blob[i:i + 16]) + ',\n')
    f.write('};\n#endif\n')
print('wrote cn_data_full.h')
