# -*- coding: utf-8 -*-
"""Compare BOOT.BIN vs EBOOT.BIN disc0/sce_lbn tables; dump PARAM.SFO."""
import re, struct

ISO = r"C:\Users\凯梦\.dsh\attachments\v1\files\16\164fc979de23d3732b3eb594569c5f12dabe11db41b855a13f9b1ce9d3b4101e\女神异闻录2罪_完成版_20261116_11.iso"

def read(off, size):
    with open(ISO, 'rb') as f:
        f.seek(off)
        return f.read(size)

boot = read(0x110000, 0x760000 - 0x110000)
eboot_off = 0x60BFB800
eboot = read(eboot_off, 6609736)

def table(img, label):
    pat = re.compile(rb'disc0:/sce_lbn0x[0-9a-f]+_size0x[0-9a-f]+')
    print(f'--- {label}: {len(pat.findall(img))} sce_lbn refs ---')
    return {m.group().decode() for m in pat.finditer(img)}

tb = table(boot, 'BOOT.BIN')
te = table(eboot, 'EBOOT.BIN')
print('only in BOOT:', len(tb - te))
print('only in EBOOT:', len(te - tb))
for s in sorted(te - tb)[:30]:
    print('   E:', s)
for s in sorted(tb - te)[:30]:
    print('   B:', s)

print('\n=== EBOOT disc0/name refs ===')
pat = re.compile(rb'[\x20-\x7e]{6,}')
for m in pat.finditer(eboot):
    s = m.group().decode('ascii')
    if 'P2PT_ALL' in s or s.startswith('disc0:/PSP_GAME/USRDIR/pack') or 'sce_lbn' in s and 'P2PT' in s:
        print('0x%06X %s' % (m.start(), s))

print('\n=== PARAM.SFO raw head ===')
sfo = read(56512 * 2048, 560)
print(sfo[:48].hex(' '))
for m in re.finditer(rb'[\x20-\x7e]{3,}', sfo):
    print('0x%03X %s' % (m.start(), m.group().decode('ascii')))
