# -*- coding: utf-8 -*-
"""Compare CN runtime RAM (from PPSSPP state) with retail runtime RAM dumps.

state_offset = (ram_addr - 0x08800000) + 0x48
"""
import io
import struct

STATE = r'D:\ds工作区\p2umd\work\state_out\state_tail'
RT_SEG0 = r'D:\ds工作区\p2umd\work\retail_seg0.bin'
RT_SEG1 = r'D:\ds工作区\p2umd\work\retail_seg1.bin'
DELTA = 0x48
BASE = 0x08800000


def state_bytes(st, ram_addr, length):
    off = (ram_addr - BASE) + DELTA
    return st[off:off + length]


def main():
    st = io.open(STATE, 'rb').read()
    rt0 = io.open(RT_SEG0, 'rb').read()
    rt1 = io.open(RT_SEG1, 'rb').read()

    # seg0: RAM 0x08804000 .. 0x08804000+0x416060
    seg0_ram = 0x08804000
    cn0 = state_bytes(st, seg0_ram, len(rt0))
    diffs = []
    for off in range(0, len(rt0) - 4, 4):
        a = struct.unpack_from('<I', cn0, off)[0]
        b = struct.unpack_from('<I', rt0, off)[0]
        if a != b:
            diffs.append((seg0_ram + off, b, a))
    print('seg0 differing words:', len(diffs))
    for addr, old, new in diffs[:40]:
        print('  %08X: retail %08X -> cn %08X' % (addr, old, new))

    # seg1
    seg1_ram = 0x08C1A080
    cn1 = state_bytes(st, seg1_ram, len(rt1))
    diffs1 = []
    for off in range(0, len(rt1) - 4, 4):
        a = struct.unpack_from('<I', cn1, off)[0]
        b = struct.unpack_from('<I', rt1, off)[0]
        if a != b:
            diffs1.append((seg1_ram + off, b, a))
    print('seg1 differing words:', len(diffs1))
    for addr, old, new in diffs1[:20]:
        print('  %08X: retail %08X -> cn %08X' % (addr, old, new))


if __name__ == '__main__':
    main()
