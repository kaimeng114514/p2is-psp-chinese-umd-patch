# -*- coding: utf-8 -*-
"""Locate in retail memory the two game functions the CN patch replaces.

.rel.qfont rewrites VMA 0x8F6C and 0x3793CC, and .qfont.text jumps back to
0x8F74 / 0x3793D4.  The code *after* those jumps is unpatched game code, so we
can use it as a search key in the retail image (allowing for relocated
absolute addresses by matching instruction prefixes only).
"""
import struct

ELF = r'D:\ds工作区\p2umd\extract\EBOOT.BIN'
MEM = r'E:\P2CN\memdump.bin'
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
    elf = open(ELF, 'rb').read()
    mem = open(MEM, 'rb').read()
    secs = sections(elf)
    ta, to, ts = secs['.text']
    text = bytearray(elf[to:to + ts])

    ro, rs = secs['.rel.text'][1], secs['.rel.text'][2]
    for i in range(rs // 8):
        r_off, r_info = struct.unpack_from('<II', elf, ro + i * 8)
        rtype = r_info & 0xFF
        if r_off + 4 > ts:
            continue
        w = struct.unpack_from('<I', text, r_off)[0]
        if rtype == 2:
            struct.pack_into('<I', text, r_off, (w + BASE_MOD) & 0xFFFFFFFF)
        elif rtype == 4:
            t = ((w & 0x03FFFFFF) << 2) + BASE_MOD
            struct.pack_into('<I', text, r_off, (w & 0xFC000000) | ((t >> 2) & 0x03FFFFFF))

    for anchor in (0x8F74, 0x3793D4, 0x8F80, 0x3793E0):
        v = anchor - ta
        blocks = []
        for off in (0, 16, 32, 64, 96):
            if v + off + 32 > ts:
                continue
            blocks.append(bytes(text[v + off:v + off + 32]))
        for k, pat in enumerate(blocks):
            idx = mem.find(pat)
            where = hex(BASE_MEM + idx) if idx >= 0 else 'NOT FOUND'
            print('anchor %08x +%3d  -> %s' % (BASE_MOD + anchor, k * 16, where))


if __name__ == '__main__':
    main()
