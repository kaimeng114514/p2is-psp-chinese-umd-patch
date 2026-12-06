# -*- coding: utf-8 -*-
"""Disassemble EBOOT around code that references the file table (vma 0x4162xx)."""
import struct, re

P = r"D:\ds工作区\p2umd\extract\EBOOT.BIN"
d = open(P, 'rb').read()
SEG_OFF = 0xC0   # file offset -> vma

def vma2off(v):
    return v + SEG_OFF

def off2vma(o):
    return o - SEG_OFF

print('=== table area (vma 0x416240 - 0x416400) ===')
for v in range(0x416240, 0x416400, 0x10):
    o = vma2off(v)
    print('vma 0x%06X: %s  %s' % (v, d[o:o+16].hex(' '),
                                  ''.join(chr(c) if 32 <= c < 127 else '.' for c in d[o:o+16])))

print('\n=== lui 0x0041 occurrences in text ===')
text_end = 0x416060
hits = []
for o in range(0, text_end, 4):
    w = struct.unpack_from('<I', d, o)[0]
    if (w >> 26) == 0x0F and (w & 0xFFFF) == 0x0041:
        hits.append(off2vma(o))
print('count:', len(hits), [hex(h) for h in hits[:40]])

def disasm_at(vma, count=14):
    print(f'\n--- code around vma 0x{vma:06X} ---')
    base = vma - 4 * 4
    for i in range(count):
        v = base + i * 4
        o = vma2off(v)
        w = struct.unpack_from('<I', d, o)[0]
        # decode a handful of common forms for readability
        op = w >> 26
        rs = (w >> 21) & 0x1F
        rt = (w >> 16) & 0x1F
        imm = w & 0xFFFF
        if op == 0x0F:
            s = f'lui   ${rt}, 0x{imm:04X}'
        elif op == 0x09:
            s = f'addiu ${rt}, ${rs}, 0x{imm:04X}'
        elif op == 0x0D:
            s = f'ori   ${rt}, ${rs}, 0x{imm:04X}'
        elif op == 0x23:
            s = f'lw    ${rt}, 0x{imm:04X}(${rs})'
        elif op == 0x2B:
            s = f'sw    ${rt}, 0x{imm:04X}(${rs})'
        elif op == 0x03:
            tgt = (w & 0x03FFFFFF) << 2
            s = f'jal   0x{tgt:08X}'
        elif op == 0:
            s = f'special fn=0x{w & 0x3F:02X} rd=${(w>>11)&0x1F}'
        else:
            s = ''
        mark = '  <<<' if v == vma else ''
        print(f'0x{v:06X}: {w:08X}  {s}{mark}')

for h in hits[:6]:
    disasm_at(h)
