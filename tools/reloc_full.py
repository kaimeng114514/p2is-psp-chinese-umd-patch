# -*- coding: utf-8 -*-
"""Apply ALL PRX relocation types (16/32/26/HI16/LO16) and re-compare.

The earlier comparison only handled type 2 and 4, leaving every lui/addiu pair
unrelocated, which made the two builds look 84% similar when they may in fact
be the same code.  This version implements the HI16/LO16 pairing used by the
PSP loader.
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


def relocate(text, elf, rel_off, rel_size, ta=0x24):
    R16, R32, R26, HI16, LO16 = 1, 2, 4, 5, 6
    n = rel_size // 8
    relocs = []
    for i in range(n):
        off, info = struct.unpack_from('<II', elf, rel_off + i * 8)
        relocs.append((off - ta, info & 0xFF))

    stats = {}
    i = 0
    while i < len(relocs):
        off, typ = relocs[i]
        stats[typ] = stats.get(typ, 0) + 1
        if off + 4 > len(text):
            i += 1
            continue
        w = struct.unpack_from('<I', text, off)[0]
        if typ == R32:
            struct.pack_into('<I', text, off, (w + BASE_MOD) & 0xFFFFFFFF)
        elif typ == R26:
            target = ((w & 0x03FFFFFF) << 2) + BASE_MOD
            struct.pack_into('<I', text, off, (w & 0xFC000000) | ((target >> 2) & 0x03FFFFFF))
        elif typ == HI16:
            # find the paired LO16 that follows
            j = i + 1
            while j < len(relocs) and relocs[j][1] != LO16:
                j += 1
            if j < len(relocs):
                loff, _ = relocs[j]
                if loff + 4 <= len(text):
                    lo_w = struct.unpack_from('<I', text, loff)[0]
                    lo_imm = lo_w & 0xFFFF
                    value = (w & 0xFFFF) * 0x10000 + lo_imm
                    value = (value + BASE_MOD) & 0xFFFFFFFF
                    struct.pack_into('<I', text, off, (w & 0xFFFF0000) | ((value >> 16) & 0xFFFF))
                    struct.pack_into('<I', text, loff, (lo_w & 0xFFFF0000) | (value & 0xFFFF))
        elif typ == LO16:
            pass  # handled by the HI16 pass
        i += 1
    return stats


def main():
    elf = open(ELF, 'rb').read()
    mem = open(MEM, 'rb').read()
    secs = sections(elf)
    ta, to, ts = secs['.text']
    text = bytearray(elf[to:to + ts])
    rel_off, rel_size = secs['.rel.text'][1], secs['.rel.text'][2]
    stats = relocate(text, elf, rel_off, rel_size)
    print('reloc types:', stats)

    page = 0x1000
    same = 0
    total = 0
    worst = []
    for base in range(0, ts, page):
        a = text[base:base + page]
        vma = ta + base
        moff = BASE_MOD + vma - BASE_MEM
        if moff < 0 or moff + len(a) > len(mem):
            continue
        b = mem[moff:moff + len(a)]
        eq = sum(1 for x, y in zip(a, b) if x == y)
        same += eq
        total += len(a)
        if eq / len(a) < 0.5:
            worst.append((vma, eq / len(a)))
    print('overall match: %.2f%% (%d/%d bytes)' % (100.0 * same / total, same, total))
    print('pages under 50%%: %d' % len(worst))
    for vma, r in worst[:12]:
        print('  %08x  %.1f%%' % (BASE_MOD + vma, r * 100))


if __name__ == '__main__':
    main()
