# -*- coding: utf-8 -*-
"""Find code that references the file-table around vma 0x416260-0x416360."""
import struct

P = r"D:\ds工作区\p2umd\extract\EBOOT.BIN"
d = open(P, 'rb').read()
SEG_OFF = 0xC0

def off2vma(o): return o - SEG_OFF
def vma2off(v): return v + SEG_OFF

def word(v):
    return struct.unpack_from('<I', d, vma2off(v))[0]

def is_lui(w): return (w >> 26) == 0x0F
def is_addiu(w): return (w >> 26) == 0x09
def is_ori(w): return (w >> 26) == 0x0D

text_end = 0x416060
targets = []
for o in range(0, text_end, 4):
    w = struct.unpack_from('<I', d, o)[0]
    if not is_lui(w): continue
    rt = (w >> 16) & 0x1F
    hi = w & 0xFFFF
    if hi != 0x0041: continue
    # look at next 4 instructions for addiu/ori with same rt
    for k in range(1, 5):
        v = off2vma(o) + 4 * k
        if v >= text_end: break
        w2 = word(v)
        if is_addiu(w2) or is_ori(w2):
            rs = (w2 >> 21) & 0x1F
            rt2 = (w2 >> 16) & 0x1F
            lo = w2 & 0xFFFF
            if rs == rt and rt2 == rt:
                addr = (0x0041 << 16) + lo
                if 0x416200 <= addr <= 0x416400:
                    targets.append((off2vma(o), addr, k))
                break

print(f'found {len(targets)} lui/addiu refs into 0x4162xx-0x4164xx')
seen = set()
for v, addr, k in targets[:20]:
    print(f'  code vma 0x{v:06X} -> 0x{addr:06X} (+{k} instr)')
    seen.add(v)

def disasm(vma, n=20):
    print(f'\n===== function @ 0x{vma:06X} =====')
    for i in range(n):
        v = vma + 4 * i
        w = word(v)
        op = w >> 26
        rs = (w >> 21) & 0x1F
        rt = (w >> 16) & 0x1F
        imm = w & 0xFFFF
        if op == 0x0F: s = f'lui   ${rt}, 0x{imm:04X}'
        elif op == 0x09: s = f'addiu ${rt}, ${rs}, 0x{imm:04X}'
        elif op == 0x0D: s = f'ori   ${rt}, ${rs}, 0x{imm:04X}'
        elif op == 0x23: s = f'lw    ${rt}, 0x{imm:04X}(${rs})'
        elif op == 0x2B: s = f'sw    ${rt}, 0x{imm:04X}(${rs})'
        elif op == 0x03: s = f'jal   0x{(w & 0x3FFFFFF) << 2:08X}'
        elif op == 0x35: s = f'lhu   ${rt}, 0x{imm:04X}(${rs})'
        elif op == 0x31: s = f'lhu   ${rt}, 0x{imm:04X}(${rs})'
        elif op == 0: s = f'special fn=0x{w & 0x3F:02X}'
        elif op in (0x04, 0x05):
            s = f'{"beq" if op == 4 else "bne"} ${rs}, ${rt}, 0x{v + 4 + (imm << 2):06X}'
        else: s = ''
        print(f'0x{v:06X}: {w:08X}  {s}')

for v in list(seen)[:3]:
    disasm(v - 16, 24)
