# -*- coding: utf-8 -*-
"""Search the decompressed PPSSPP savestate for CN-vs-retail data markers."""
import io

STATE = r'D:\ds工作区\p2umd\work\state_out\state_tail'
CN = r'D:\ds工作区\p2umd\work\iso_eboot.bin'
RT_SEG0 = r'D:\ds工作区\p2umd\work\retail_seg0.bin'
RT_SEG1 = r'D:\ds工作区\p2umd\work\retail_seg1.bin'


def find_all(hay, needle, limit=8):
    out = []
    i = hay.find(needle)
    while i >= 0 and len(out) < limit:
        out.append(i)
        i = hay.find(needle, i + 1)
    return [hex(x) for x in out]


def main():
    st = io.open(STATE, 'rb').read()
    cn = io.open(CN, 'rb').read()
    rt0 = io.open(RT_SEG0, 'rb').read()
    rt1 = io.open(RT_SEG1, 'rb').read()
    print('state', len(st))

    # CN codetable (from the CN EBOOT .rodata block at VMA 0x3D246C)
    cn_tbl = cn[0x393240 + (0x3D246C - 0x393180):][:0x40]
    print('CN rodata block head:', cn_tbl.hex())
    print('  in state:', find_all(st, cn_tbl))

    # retail .rodata at same VMA (from retail seg0)
    rt_tbl = rt0[0x3D246C:0x3D246C + 0x40]
    print('retail rodata head:', rt_tbl.hex())
    print('  in state:', find_all(st, rt_tbl))

    # .data codetable region: CN EBOOT .data at VMA 0x41CD20
    cn_ct = cn[0x416140 + (0x41CD20 - 0x416080):][:0x40]
    rt_ct = rt1[0x41CD20 - 0x416080:][:0x40]
    print('CN .data table head:', cn_ct.hex())
    print('  in state:', find_all(st, cn_ct))
    print('retail .data table head:', rt_ct.hex())
    print('  in state:', find_all(st, rt_ct))

    # segment 1 string table area (settings menu), CN bytes at VMA 0x4750BA-0x40
    off = 0x416140 + (0x4750BA - 0x416080) - 0x40
    cn_str = cn[off:off + 0x40]
    print('CN settings table head:', cn_str.hex())
    print('  in state:', find_all(st, cn_str))

    # draw function prologue (0x8F6C) in state (CN file bytes = j 0x3BC0)
    draw = cn[0xE4 + (0x8F6C - 0x24):][:0x10]
    print('draw entry bytes:', draw.hex())
    print('  in state:', find_all(st, draw))


if __name__ == '__main__':
    main()
