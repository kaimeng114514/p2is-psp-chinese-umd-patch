# -*- coding: utf-8 -*-
"""Analyze the decrypted EBOOT/BOOT ELF from the CN ISO: find references to the
P2PT_ALL path strings and figure out how the game opens the CPK."""
import struct, sys, os

ISO = r"C:\Users\凯梦\.dsh\attachments\v1\files\16\164fc979de23d3732b3eb594569c5f12dabe11db41b855a13f9b1ce9d3b4101e\女神异闻录2罪_完成版_20261116_11.iso"
OUT = r"D:\ds工作区\p2umd\extract"
os.makedirs(OUT, exist_ok=True)

def read(off, size):
    with open(ISO, 'rb') as f:
        f.seek(off)
        return f.read(size)

eboot = read(0x60BFB800, 6609736)
open(os.path.join(OUT, 'EBOOT.BIN'), 'wb').write(eboot)

def elf_info(data, name):
    assert data[:4] == b'\x7fELF', name
    phoff, = struct.unpack('<I', data[28:32])
    shoff, = struct.unpack('<I', data[32:36])
    phnum, phentsize = struct.unpack('<HH', data[44:48])
    print(f'== {name}: size={len(data)} phoff=0x{phoff:X} phnum={phnum} shoff=0x{shoff:X}')
    segs = []
    for i in range(phnum):
        o = phoff + i * phentsize
        p_type, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_flags, p_align = \
            struct.unpack('<IIIIIIII', data[o:o+32])
        if p_type == 1:
            segs.append((p_vaddr, p_offset, p_filesz))
            print(f'  LOAD vaddr=0x{p_vaddr:08X} off=0x{p_offset:X} filesz=0x{p_filesz:X} memsz=0x{p_memsz:X} flags={p_flags}')
    return segs

def vma_to_off(segs, vma):
    for v, o, sz in segs:
        if v <= vma < v + sz:
            return o + (vma - v)
    return None

segs = elf_info(eboot, 'EBOOT.BIN')

STRINGS = [
    'disc0:/PSP_GAME/USRDIR/pack/P2PT_ALL.cpk',
    'disc0:/sce_lbn0x43dc0_size0xee454b0',
]

# runtime addresses seen in the v7 log
RUNTIME = {
    'disc0:/PSP_GAME/USRDIR/pack/P2PT_ALL.cpk': [0x08C13A60, 0x08CBBF24, 0x08EA3818, 0x08EAC740, 0x08EB06A0],
    'disc0:/sce_lbn0x43dc0_size0xee454b0': [0x08C13A8C],
}

print('\n=== string presence in file ===')
for s in STRINGS:
    b = s.encode()
    idx = 0
    hits = []
    while True:
        i = eboot.find(b, idx)
        if i < 0:
            break
        hits.append(i)
        idx = i + 1
    print(f'{s!r}: {len(hits)} hits at file offsets', [hex(h) for h in hits])
    for h in hits:
        # find containing vaddr
        for v, o, sz in segs:
            if o <= h < o + sz:
                print(f'   file 0x{h:X} -> vma 0x{v + (h - o):08X}')
                break

print('\n=== pointer references to those vaddrs ===')
targets = set()
for s, addrs in RUNTIME.items():
    for a in addrs:
        targets.add(a)
for t in sorted(targets):
    pat = struct.pack('<I', t)
    idx = 0
    refs = []
    while True:
        i = eboot.find(pat, idx)
        if i < 0:
            break
        refs.append(i)
        idx = i + 1
        if len(refs) > 10:
            break
    print(f'ptr 0x{t:08X}: {len(refs)} refs at file offsets', [hex(r) for r in refs])
    for r in refs[:10]:
        for v, o, sz in segs:
            if o <= r < o + sz:
                print(f'   file 0x{r:X} -> vma 0x{v + (r - o):08X}')
                break
