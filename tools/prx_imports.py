# -*- coding: utf-8 -*-
"""List import libraries + NIDs of a PSP PRX/ELF."""
import struct, sys

TYPE_SIZES = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 8, 7: 8, 8: 4, 9: 8, 10: 4, 11: 8}

def cstr(data, off):
    end = data.find(b'\x00', off)
    if end < 0:
        end = len(data)
    return data[off:end].decode('latin1')

def main(path):
    d = open(path, 'rb').read()
    e_shoff, = struct.unpack('<I', d[32:36])
    e_shentsize, e_shnum, e_shstrndx = struct.unpack('<HHH', d[46:52])
    secs = []
    for i in range(e_shnum):
        o = e_shoff + i * e_shentsize
        name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack('<IIIIIIIIII', d[o:o+40])
        secs.append(dict(name=name, type=typ, addr=addr, off=off, size=size, entsize=entsize))
    shstr = secs[e_shstrndx]
    def sname(i):
        return cstr(d, shstr['off'] + secs[i]['name'])
    print(f'== {path} ({len(d)} bytes) ==')
    for i, s in enumerate(secs):
        s['sname'] = sname(i)
        print(f'  [{i:2d}] {s["sname"]:<28} type=0x{s["type"]:08X} addr=0x{s["addr"]:X} size=0x{s["size"]:X}')
    # find lib stub section
    def sec(*names):
        for s in secs:
            if s['sname'] in names:
                return s
        return None
    stub = sec('.lib.stub')
    resident = sec('.rodata.sceResident')
    nidsec = sec('.rodata.sceNid')
    if not stub:
        print('no .lib.stub')
        return
    print('\nImports:')
    off = stub['off']
    n = stub['size'] // 20
    for i in range(n):
        e = off + i * 20
        namep, flags, size, nidp, funcp = struct.unpack('<IIIII', d[e:e+20])
        name = cstr(d, resident['off'] + (namep - resident['addr'])) if resident else '?'
        # NID count: size low byte? pspsdk uses size field = 5 | count<<8
        count = (size >> 8) & 0xFF
        nids = []
        if nidsec and count:
            no = nidsec['off'] + (nidp - nidsec['addr'])
            for k in range(count):
                nids.append(struct.unpack('<I', d[no + k*4:no + k*4 + 4])[0])
        print(f'  lib={name!r} flags=0x{flags:08X} size=0x{size:X} count={count} funcs=0x{funcp:X}')
        for x in nids:
            print(f'      0x{x:08X}')

if __name__ == '__main__':
    for p in sys.argv[1:]:
        main(p)
