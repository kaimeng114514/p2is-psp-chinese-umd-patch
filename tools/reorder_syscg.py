# -*- coding: utf-8 -*-
"""Build a reordered CN syscg.bin (JP page layout first) and patch it into a CPK copy.

Hypothesis: the UMD engine enumerates MIG pages in file order; the CN font puts
3 small pages + 1 extra big page (A5) BEFORE the 31 JP big pages, shifting every
glyph index by 1-4 pages -> wrong Chinese characters while line positions stay
correct.

Variant V1: move the 31 JP-order big pages to the front, then the A5 page,
then all small pages. File size (and therefore CPK offsets) stay identical.
"""
import struct, re, os, shutil

CN_CPK = r'D:\ds工作区\p2umd\cpk\P2PT_ALL_cn.cpk'
OUT_CPK = r'D:\ds工作区\p2umd\cpk\P2PT_ALL_cn_reorder.cpk'
SYS_OFF = 0xB1E000          # content_offset 0x3800 + FileOffset 0xB1A800
SYS_SIZE = 1184960


def main():
    data = bytearray(open(CN_CPK, 'rb').read())
    syscg = bytes(data[SYS_OFF:SYS_OFF + SYS_SIZE])
    offs = [m.start() for m in re.finditer(b'MIG.00.1PSP', syscg)]
    assert len(offs) == 48, len(offs)
    header = syscg[:offs[0]]
    blocks = []
    for i, o in enumerate(offs):
        end = offs[i + 1] if i + 1 < len(offs) else len(syscg)
        blocks.append(syscg[o:end])
    # page kinds
    big = [i for i, o in enumerate(offs) if struct.unpack('<I', syscg[o + 0x14:o + 0x18])[0] == 0x8100]
    small = [i for i in range(len(offs)) if i not in big]
    print('big pages:', big)
    print('small pages:', small)
    assert big[0] == 3, big[:3]          # page 3 = the new A5 page
    jp_order = big[1:]                    # pages 4..34 = JP's 31 pages
    a5 = big[:1]                          # page 3
    order = jp_order + a5 + small
    new = bytearray(header)
    for i in order:
        new += blocks[i]
    assert len(new) == SYS_SIZE, (len(new), SYS_SIZE)
    print('built reordered syscg, size', len(new))
    data[SYS_OFF:SYS_OFF + SYS_SIZE] = new
    open(OUT_CPK, 'wb').write(data)
    print('wrote', OUT_CPK, os.path.getsize(OUT_CPK))
    # also save the standalone syscg for reference
    open(r'D:\ds工作区\p2umd\work\cn_syscg_reorder.bin', 'wb').write(new)


if __name__ == '__main__':
    main()
