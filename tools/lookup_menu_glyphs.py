# -*- coding: utf-8 -*-
"""Parse MIG sections of cn_syscg.bin and look up menu codes in Section 4 tables."""
import io
import struct

CN = r'D:\ds工作区\p2umd\work\cn_syscg.bin'
RT1 = r'D:\ds工作区\p2umd\work\retail_seg1.bin'

# menu table codes from retail seg1 (first several items)
MENU_CODES = [0x01B4, 0x0261, 0x0429, 0x01C8, 0x01C2, 0x012C, 0x012D, 0x02FB, 0x02FC,
              0x0130, 0x012E, 0x024D, 0x0015, 0x00C7, 0x01BF, 0x01FD, 0x00C6, 0x001A]


def migs(d):
    out = []
    pos = 0
    while True:
        pos = d.find(b'MIG.00.1PSP', pos)
        if pos < 0:
            break
        out.append(pos)
        pos += 1
    return out


def sections(d, base):
    ents = []
    ep = base + 0x20
    for _ in range(8):
        if ep + 16 > len(d):
            break
        vals = struct.unpack_from('<IIII', d, ep)
        eid, eoff, esize, etype = vals
        if eid > 100 or eoff > len(d) or esize > len(d):
            break
        ents.append((eid, eoff, esize, etype))
        ep += 16
    return ents


def main():
    d = io.open(CN, 'rb').read()
    ms = migs(d)
    print('migs:', len(ms))
    found = {}
    for mi, base in enumerate(ms):
        secs = sections(d, base)
        for eid, eoff, esize, etype in secs:
            off = base + eoff
            if off + 16 > len(d):
                continue
            # scan for 16-byte char entries: first u16 == a menu code, plausible coords
            for code in MENU_CODES:
                if code in found:
                    continue
                pat = struct.pack('<H', code)
                p = d.find(pat, off, min(off + esize, len(d)))
                cnt = 0
                while p >= 0 and cnt < 3:
                    # validate entry
                    e = d[p:p + 16]
                    if len(e) == 16:
                        c, x, y, w, h, page, adv, flags = struct.unpack('<8H', e)
                        if c == code and w <= 64 and h <= 64 and page < 64:
                            found[code] = (mi, eid, base, p, x, y, w, h, page)
                    p = d.find(pat, p + 1, min(off + esize, len(d)))
                    cnt += 1
    for code in MENU_CODES[:12]:
        if code in found:
            mi, eid, base, p, x, y, w, h, page = found[code]
            print('code %04X: MIG[%d] sec%d base 0x%X entry@0x%X x=%d y=%d w=%d h=%d page=%d'
                  % (code, mi, eid, base, p, x, y, w, h, page))
        else:
            print('code %04X: not found' % code)


if __name__ == '__main__':
    main()
