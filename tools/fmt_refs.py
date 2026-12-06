# -*- coding: utf-8 -*-
"""Look for path format strings in EBOOT and find the code that references them."""
import struct

P = r"D:\ds工作区\p2umd\extract\EBOOT.BIN"
d = open(P, 'rb').read()
OFF = 0xC0
TEXT_END = 0x416060

NEEDLES = [
    b'disc0:/PSP_GAME/USRDIR/pack/%s',
    b'disc0:/PSP_GAME/USRDIR/%s',
    b'disc0:/sce_lbn0x',
    b'disc0:/PSP_GAME/USRDIR/pack/P2PT_ALL.cpk',
    b'P2PT_ALL.cpk',
    b'disc0:/%s',
    b'disc0:',
]

print('=== string presence ===')
for n in NEEDLES:
    hits = []
    i = 0
    while True:
        j = d.find(n, i)
        if j < 0: break
        hits.append(j - OFF)
        i = j + 1
        if len(hits) > 6: break
    print(f'{n!r}: {len(hits)} -> vma', [hex(h) for h in hits])

def w(v): return struct.unpack_from('<I', d, v + OFF)[0]

def code_refs(target_vma):
    """find lui/addiu or lui/ori pairs yielding target"""
    res = []
    hi = (target_vma >> 16) & 0xFFFF
    lo = target_vma & 0xFFFF
    for o in range(0, TEXT_END, 4):
        x = w(o)
        if (x >> 26) != 0x0F: continue
        rt = (x >> 16) & 0x1F
        if (x & 0xFFFF) != hi: continue
        for k in range(1, 5):
            v = o + 4 * k
            if v >= TEXT_END: break
            y = w(v)
            if (y >> 26) in (0x09, 0x0D):
                rs = (y >> 21) & 0x1F
                rt2 = (y >> 16) & 0x1F
                if rs == rt and rt2 == rt and (y & 0xFFFF) == lo:
                    res.append(o)
                break
    return res

print('\n=== code refs to format strings ===')
for n in [b'disc0:/PSP_GAME/USRDIR/pack/%s', b'disc0:/PSP_GAME/USRDIR/%s', b'P2PT_ALL.cpk', b'disc0:/%s']:
    i = d.find(n)
    if i < 0: continue
    vma = i - OFF
    refs = code_refs(vma)
    print(f'{n!r} @ 0x{vma:06X}: {len(refs)} refs', [hex(r) for r in refs])

def disasm(vma, n=16):
    print(f'\n--- 0x{vma:06X} ---')
    for i in range(n):
        v = vma + 4 * i
        x = w(v)
        op = x >> 26; rs = (x >> 21) & 0x1F; rt = (x >> 16) & 0x1F; imm = x & 0xFFFF
        if op == 0x0F: s = f'lui   ${rt}, 0x{imm:04X}'
        elif op == 0x09: s = f'addiu ${rt}, ${rs}, 0x{imm:04X}'
        elif op == 0x0D: s = f'ori   ${rt}, ${rs}, 0x{imm:04X}'
        elif op == 0x23: s = f'lw    ${rt}, 0x{imm:04X}(${rs})'
        elif op == 0x2B: s = f'sw    ${rt}, 0x{imm:04X}(${rs})'
        elif op == 0x03: s = f'jal   0x{(x & 0x3FFFFFF) << 2:06X}'
        elif op == 0x0F: s = 'lui'
        elif op == 0x04: s = f'beq   ${rs}, ${rt}, 0x{v + 4 + (imm << 2):06X}'
        elif op == 0x05: s = f'bne   ${rs}, ${rt}, 0x{v + 4 + (imm << 2):06X}'
        elif op == 0x0C: s = f'andi  ${rt}, ${rs}, 0x{imm:04X}'
        elif op == 0x24: s = f'lbu   ${rt}, 0x{imm:04X}(${rs})'
        elif op == 0x28: s = f'sb    ${rt}, 0x{imm:04X}(${rs})'
        elif op == 0: s = f'special fn=0x{x & 0x3F:02X}'
        else: s = ''
        print(f'0x{v:06X}: {x:08X}  {s}')

for n in [b'disc0:/PSP_GAME/USRDIR/pack/%s']:
    i = d.find(n)
    if i >= 0:
        for r in code_refs(i - OFF)[:2]:
            disasm(r - 40, 28)
