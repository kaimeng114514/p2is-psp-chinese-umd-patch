# -*- coding: utf-8 -*-
"""Apply the CN EBOOT's PRX relocations, then compare with the retail memory image.

The ELF in the ISO is unrelocated: every absolute address in .text is still a
placeholder until the loader fixes it.  Comparing raw file bytes with a running
image therefore understates the similarity.  This script applies .rel.text with
the standard load base and measures the similarity again.
"""
import struct

ELF = r'D:\ds工作区\p2umd\extract\EBOOT.BIN'
MEM = r'E:\P2CN\memdump.bin'
BASE_MOD = 0x08804000
BASE_MEM = 0x08800000

R_MIPS_32 = 2
R_MIPS_26 = 4


def sections(data):
    e_shoff = struct.unpack_from('<I', data, 0x20)[0]
    e_shentsize = struct.unpack_from('<H', data, 0x2E)[0]
    e_shnum = struct.unpack_from('<H', data, 0x30)[0]
    e_shstrndx = struct.unpack_from('<H', data, 0x32)[0]
    shstr_off = struct.unpack_from('<I', data, e_shoff + e_shstrndx * e_shentsize + 0x10)[0]

    def name(off):
        end = data.index(b'\0', shstr_off + off)
        return data[shstr_off + off:end].decode()

    out = {}
    for i in range(e_shnum):
        o = e_shoff + i * e_shentsize
        nm = name(struct.unpack_from('<I', data, o)[0])
        addr, off, size = struct.unpack_from('<III', data, o + 0x0C)
        out[nm] = (addr, off, size)
    return out


def main():
    elf = open(ELF, 'rb').read()
    mem = open(MEM, 'rb').read()
    secs = sections(elf)

    text_addr, text_off, text_size = secs['.text']
    text = bytearray(elf[text_off:text_off + text_size])

    rel_off, rel_size = secs['.rel.text'][1], secs['.rel.text'][2]
    count = rel_size // 8
    applied = 0
    for i in range(count):
        r_offset, r_info = struct.unpack_from('<II', elf, rel_off + i * 8)
        rtype = r_info & 0xFF
        if r_offset + 4 > text_size:
            continue
        p = r_offset
        w = struct.unpack_from('<I', text, p)[0]
        if rtype == R_MIPS_32:
            struct.pack_into('<I', text, p, (w + BASE_MOD) & 0xFFFFFFFF)
            applied += 1
        elif rtype == R_MIPS_26:
            target = ((w & 0x03FFFFFF) << 2) + BASE_MOD
            struct.pack_into('<I', text, p, (w & 0xFC000000) | ((target >> 2) & 0x03FFFFFF))
            applied += 1
    print('relocs applied:', applied, 'of', count)

    # compare in 4 KB pages
    page = 0x1000
    same = 0
    total = 0
    interesting = []
    for base in range(0, text_size, page):
        a = text[base:base + page]
        vma = text_addr + base
        moff = BASE_MOD + vma - BASE_MEM
        if moff < 0 or moff + len(a) > len(mem):
            continue
        b = mem[moff:moff + len(a)]
        eq = sum(1 for x, y in zip(a, b) if x == y)
        same += eq
        total += len(a)
        if base % 0x100000 == 0:
            interesting.append((vma, eq / len(a)))
    print('overall match: %.2f%% (%d/%d bytes)' % (100.0 * same / total, same, total))
    print('per-1MB match:')
    for vma, r in interesting:
        print('  %08x  %.1f%%' % (BASE_MOD + vma, r * 100))

    # what about the hook site specifically?
    hook = 0xD4DF8 - text_addr
    moff = BASE_MOD + 0xD4DF8 - BASE_MEM
    a = bytes(text[hook:hook + 16])
    b = mem[moff:moff + 16]
    print('hook site: cn=%s mem=%s' % (a.hex(), b.hex()))


if __name__ == '__main__':
    main()
