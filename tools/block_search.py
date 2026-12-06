# -*- coding: utf-8 -*-
"""Search the relocated CN .text blocks inside the retail memory image."""
import struct

ELF = r'D:\ds工作区\p2umd\extract\EBOOT.BIN'
MEM = r'E:\P2CN\memdump.bin'
BASE_MOD = 0x08804000
BASE_MEM = 0x08800000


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
    for i in range(rel_size // 8):
        r_offset, r_info = struct.unpack_from('<II', elf, rel_off + i * 8)
        rtype = r_info & 0xFF
        if r_offset + 4 > text_size:
            continue
        w = struct.unpack_from('<I', text, r_offset)[0]
        if rtype == 2:
            struct.pack_into('<I', text, r_offset, (w + BASE_MOD) & 0xFFFFFFFF)
        elif rtype == 4:
            target = ((w & 0x03FFFFFF) << 2) + BASE_MOD
            struct.pack_into('<I', text, r_offset, (w & 0xFC000000) | ((target >> 2) & 0x03FFFFFF))

    hits = []
    for vma in range(0, text_size - 64, 0x4000):
        pat = bytes(text[vma:vma + 64])
        if pat.count(0) > 48:
            continue
        idx = mem.find(pat)
        if idx >= 0:
            hits.append((BASE_MOD + text_addr + vma, BASE_MEM + idx))
    print('64-byte block matches: %d' % len(hits))
    for cn, rt in hits[:10]:
        print('  cn=%08x -> retail=%08x  (delta=%+d)' % (cn, rt, rt - cn))


if __name__ == '__main__':
    main()
