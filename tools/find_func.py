# -*- coding: utf-8 -*-
"""Locate the retail equivalent of the CN function that contains the hook.

Builds differ in addresses and sometimes register allocation, so we compare
instructions by (opcode, funct) and allow a mismatch budget.  A rare anchor
sequence narrows the search, then the whole function is scored.
"""
import struct

ELF = r'D:\ds工作区\p2umd\extract\EBOOT.BIN'
MEM = r'E:\P2CN\memdump.bin'
BASE_MOD = 0x08804000
BASE_MEM = 0x08800000
FUNC_START = 0x088D8B78
FUNC_END   = 0x088D8F00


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

    fstart = FUNC_START - BASE_MOD - ta
    n = (FUNC_END - FUNC_START) // 4
    words = [struct.unpack_from('<I', text, fstart + i * 4)[0] for i in range(n)]

    def key(w):
        return ((w >> 26) << 6) | (w & 0x3F)

    keys = [key(w) for w in words]
    print('function words:', n)

    # retail memory as word array
    mw = len(mem) // 4
    mkeys = struct.unpack('<%dH' % mw, mem[:mw * 4].replace(b'', b'')) if False else None
    # build small-key array manually (fast enough)
    import array
    a = array.array('H', [0]) * mw
    for i in range(mw):
        a[i] = key(struct.unpack_from('<I', mem, i * 4)[0])
    pat_keys = a.tobytes()

    # anchor search with 8-key windows, several offsets
    best = []
    for off in range(0, n - 8, 24):
        pat = pat_keys[off * 2:(off + 8) * 2]
        idx = 0
        while True:
            pos = pat_keys.find(pat, idx)
            if pos < 0:
                break
            idx = pos + 2
            cand = pos // 2 - off
            if cand < 0 or cand + n > mw:
                continue
            score = sum(1 for i in range(n) if a[cand + i] == keys[i])
            best.append((score / n, cand))
    best.sort(reverse=True)
    seen = set()
    print('top candidate matches:')
    for ratio, cand in best:
        addr = BASE_MEM + cand * 4
        if addr in seen:
            continue
        seen.add(addr)
        print('  retail=%08x  match=%.1f%%' % (addr, ratio * 100))
        if len(seen) >= 8:
            break


if __name__ == '__main__':
    main()
