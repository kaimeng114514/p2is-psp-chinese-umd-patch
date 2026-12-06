# -*- coding: utf-8 -*-
"""Fingerprint search: locate the retail equivalent of the CN hook neighbourhood.

The two EBOOTs are different builds, so absolute addresses and even register
allocation differ.  We therefore normalise every instruction to (opcode, funct)
and look for a run of instructions in the retail memory image that matches the
CN code around the hook site.
"""
import struct
import sys

MEM = r'E:\P2CN\memdump.bin'
ELF = r'D:\ds工作区\p2umd\extract\EBOOT.BIN'
BASE_MEM = 0x08800000
BASE_MOD = 0x08804000
HOOK_VMA = 0xD4DF8


def elf_segments(data):
    phoff = struct.unpack_from('<I', data, 0x1C)[0]
    phes = struct.unpack_from('<H', data, 0x2A)[0]
    phn = struct.unpack_from('<H', data, 0x2C)[0]
    segs = []
    for i in range(phn):
        o = phoff + i * phes
        if struct.unpack_from('<I', data, o)[0] == 1:
            p_off, p_va, p_pa, p_fs, p_ms = struct.unpack_from('<IIIII', data, o + 4)
            segs.append((p_va, p_off, p_fs))
    return segs


def key(w):
    """Register/immediate insensitive instruction fingerprint."""
    return ((w >> 26) << 6) | (w & 0x3F)


def main():
    mem = open(MEM, 'rb').read()
    elf = open(ELF, 'rb').read()
    segs = elf_segments(elf)

    def v2o(v):
        for va, o, fs in segs:
            if va <= v < va + fs:
                return o + (v - va)
        return None

    # build fingerprints for the retail image
    n = len(mem) // 4
    mem_keys = struct.pack('<%dH' % n, *[
        key(struct.unpack_from('<I', mem, i * 4)[0]) for i in range(n)
    ])

    hook_off = v2o(HOOK_VMA)
    results = []

    # slide a window over the CN code around the hook and look for matches
    for delta in range(-0x200, 0x201, 4):
        vma = HOOK_VMA + delta
        o = v2o(vma)
        if o is None:
            continue
        for length in (48, 32, 24, 16, 12):
            pat = b''.join(
                struct.pack('<H', key(struct.unpack_from('<I', elf, o + i * 4)[0]))
                for i in range(length)
            )
            idx = mem_keys.find(pat)
            if idx >= 0:
                mem_off = idx * 2
                results.append((length, vma, BASE_MEM + mem_off))
                break

    results.sort(reverse=True)
    seen = set()
    print('best matches (length, cn_vma, retail_addr):')
    for length, vma, addr in results:
        if addr in seen:
            continue
        seen.add(addr)
        print('  len=%2d  cn=%08x  retail=%08x  (delta=%+d)' % (length, BASE_MOD + vma, addr, addr - (BASE_MOD + vma)))
        if len(seen) >= 12:
            break
    if not results:
        print('  NO MATCH')


if __name__ == '__main__':
    main()
