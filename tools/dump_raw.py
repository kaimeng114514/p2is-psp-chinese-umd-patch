# -*- coding: utf-8 -*-
"""Dump the relocated CN .text and the retail memory window for objdump.

Produces:
  raw/cn_text_reloc.bin  - CN .text with all relocations applied (VMA 0x24..)
  raw/cn_func.bin        - the function containing the p2linda hook
  raw/retail_func.bin    - the retail window at the same VMA
for offline disassembly with objdump.
"""
import os
import struct

ELF = r'D:\ds工作区\p2umd\extract\EBOOT.BIN'
MEM = r'E:\P2CN\memdump.bin'
OUT = r'D:\ds工作区\p2umd\raw'
BASE_MOD = 0x08804000
BASE_MEM = 0x08800000


def sections(data):
    e_shoff = struct.unpack_from('<I', data, 0x20)[0]
    es = struct.unpack_from('<H', data, 0x2E)[0]
    en = struct.unpack_from('<H', data, 0x30)[0]
    sx = struct.unpack_from('<H', data, 0x32)[0]
    so = struct.unpack_from('<I', data, e_shoff + sx * es + 0x10)[0]

    def name(o):
        e = data.index(b'\0', so + o)
        return data[so + o:e].decode()

    out = {}
    for i in range(en):
        o = e_shoff + i * es
        nm = name(struct.unpack_from('<I', data, o)[0])
        a, of, sz = struct.unpack_from('<III', data, o + 0x0C)
        out[nm] = (a, of, sz)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    elf = open(ELF, 'rb').read()
    mem = open(MEM, 'rb').read()
    secs = sections(elf)
    ta, to, ts = secs['.text']
    text = bytearray(elf[to:to + ts])

    # full relocation (types 1/2/4/5/6)
    ro, rs = secs['.rel.text'][1], secs['.rel.text'][2]
    relocs = []
    for i in range(rs // 8):
        off, info = struct.unpack_from('<II', elf, ro + i * 8)
        relocs.append((off - ta, info & 0xFF))
    i = 0
    while i < len(relocs):
        off, typ = relocs[i]
        if off + 4 > len(text) or off < 0:
            i += 1
            continue
        w = struct.unpack_from('<I', text, off)[0]
        if typ == 2:
            struct.pack_into('<I', text, off, (w + BASE_MOD) & 0xFFFFFFFF)
        elif typ == 4:
            t = ((w & 0x03FFFFFF) << 2) + BASE_MOD
            struct.pack_into('<I', text, off, (w & 0xFC000000) | ((t >> 2) & 0x03FFFFFF))
        elif typ == 5:
            j = i + 1
            while j < len(relocs) and relocs[j][1] != 6:
                j += 1
            if j < len(relocs):
                loff = relocs[j][0]
                if 0 <= loff and loff + 4 <= len(text):
                    lo_w = struct.unpack_from('<I', text, loff)[0]
                    value = ((w & 0xFFFF) << 16) + (lo_w & 0xFFFF) + BASE_MOD
                    value &= 0xFFFFFFFF
                    struct.pack_into('<I', text, off, (w & 0xFFFF0000) | ((value >> 16) & 0xFFFF))
                    struct.pack_into('<I', text, loff, (lo_w & 0xFFFF0000) | (value & 0xFFFF))
        i += 1

    open(os.path.join(OUT, 'cn_text_reloc.bin'), 'wb').write(text)

    # p2linda hook function: VMA 0xD4B78 .. 0xD4F80
    vstart, vend = 0xD4B78, 0xD4F80
    open(os.path.join(OUT, 'cn_func.bin'), 'wb').write(text[vstart - ta:vend - ta])

    mstart = BASE_MOD + vstart - BASE_MEM
    mend = BASE_MOD + vend - BASE_MEM
    open(os.path.join(OUT, 'retail_func.bin'), 'wb').write(mem[mstart:mend])

    print('cn_text_reloc.bin: %d bytes' % len(text))
    print('cn_func.bin: VMA %08x..%08x' % (BASE_MOD + vstart, BASE_MOD + vend))
    print('retail_func.bin: same window from retail image')


if __name__ == '__main__':
    main()
