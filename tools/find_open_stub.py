# -*- coding: utf-8 -*-
"""Parse EBOOT import stubs, find sceIoOpen stub address, list call sites."""
import struct

P = r"D:\ds工作区\p2umd\extract\EBOOT.BIN"
d = open(P, 'rb').read()
OFF = 0xC0  # file offset of vma 0

def cstr(data, off):
    e = data.find(b'\x00', off)
    return data[off:e if e >= 0 else len(data)].decode('latin1')

# section headers
e_shoff, = struct.unpack('<I', d[32:36])
e_shentsize, e_shnum, e_shstrndx = struct.unpack('<HHH', d[46:52])
secs = []
for i in range(e_shnum):
    o = e_shoff + i * e_shentsize
    name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack('<IIIIIIIIII', d[o:o+40])
    secs.append(dict(idx=i, name=name, typ=typ, flags=flags, addr=addr, off=off, size=size,
                     link=link, info=info, entsize=entsize))
shstr = secs[e_shstrndx]
for s in secs:
    s['n'] = cstr(d, shstr['off'] + s['name'])
print('sections:')
for s in secs:
    print('  [%2d] %-26s type=0x%08X addr=0x%08X size=0x%X' % (s['idx'], s['n'], s['typ'], s['addr'], s['size']))

def find(n):
    for s in secs:
        if s['n'] == n:
            return s
    return None

stub = find('.lib.stub')
res = find('.rodata.sceResident')
nid = find('.rodata.sceNid')
if not (stub and res and nid):
    print('missing sections')
    raise SystemExit

print('\nimports:')
open_stub = None
for i in range(stub['size'] // 20):
    e = stub['off'] + i * 20
    namep, flags, size, nidp, funcp = struct.unpack('<IIIII', d[e:e+20])
    nm = cstr(d, res['off'] + (namep - res['addr']))
    cnt = (size >> 16) & 0xFF
    no = nid['off'] + (nidp - nid['addr'])
    ids = [struct.unpack('<I', d[no + k*4:no + k*4 + 4])[0] for k in range(cnt)]
    print('  %-26s flags=0x%08X funcs=%d stub@0x%08X' % (nm, flags, cnt, funcp))
    for k, x in enumerate(ids):
        if x == 0x109F50BC:
            open_stub = funcp + k * 8
            print('        ** sceIoOpen  stub=0x%08X (index %d)' % (open_stub, k))
print('\nsceIoOpen stub =', hex(open_stub) if open_stub else None)

if open_stub:
    # find jal <open_stub>
    calls = []
    for o in range(0, 0x416060, 4):
        w = struct.unpack_from('<I', d, o + OFF)[0]
        if (w >> 26) == 0x03:
            tgt = (w & 0x3FFFFFF) << 2
            if tgt == open_stub:
                calls.append(o)
    print('call sites (jal):', len(calls), [hex(c) for c in calls[:30]])
