# -*- coding: utf-8 -*-
"""Check, for each CN patch injection point, how well the surrounding retail
code matches the (fully relocated) CN build at the same VMA."""
import struct
import importlib.util

spec = importlib.util.spec_from_file_location('rf', r'D:\ds工作区\p2umd\reloc_full.py')
rf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rf)

elf = open(rf.ELF, 'rb').read()
mem = open(rf.MEM, 'rb').read()
secs = rf.sections(elf)
ta, to, ts = secs['.text']
text = bytearray(elf[to:to + ts])
ro, rs = secs['.rel.text'][1], secs['.rel.text'][2]
rf.relocate(text, elf, ro, rs, ta)

BASE_MOD = rf.BASE_MOD
BASE_MEM = rf.BASE_MEM

SITES = [
    ('qfont hook A (0x8F6C)', 0x8F6C),
    ('qfont hook A cont (0x8F74)', 0x8F74),
    ('qfont hook B (0x3793CC)', 0x3793CC),
    ('qfont hook B cont (0x3793D4)', 0x3793D4),
    ('p2linda hook (0xD4DF8)', 0xD4DF8),
    ('p2linda cont A (0xD4E00)', 0xD4E00),
    ('p2linda cont B (0xD4E2C)', 0xD4E2C),
]

print('%-32s %8s %s' % ('site', 'match', 'note'))
for name, vma in SITES:
    a = vma - ta
    if a < 0 or a + 256 > ts:
        print('%-32s   n/a' % name)
        continue
    moff = BASE_MOD + vma - BASE_MEM
    if moff < 0 or moff + 256 > len(mem):
        print('%-32s   outside dump' % name)
        continue
    eq = sum(1 for i in range(256) if text[a + i] == mem[moff + i])
    note = ''
    if vma == 0xD4DF8:
        note = 'CN has patched jump here, retail has original code'
    if vma in (0x8F6C, 0x3793CC):
        note = 'CN has patched jump here, retail has original code'
    print('%-32s %5.1f%%  %s' % (name, 100.0 * eq / 256, note))

# dump the retail words at the patch sites so we can see what the original
# instruction looks like (this is what a port would overwrite)
print()
for name, vma in SITES:
    if vma not in (0x8F6C, 0x3793CC, 0xD4DF8):
        continue
    moff = BASE_MOD + vma - BASE_MEM
    words = [struct.unpack_from('<I', mem, moff + i * 4)[0] for i in range(4)]
    print('retail code at %-12s %08x: %s' % (name.split()[0], BASE_MOD + vma, ' '.join('%08x' % w for w in words)))
