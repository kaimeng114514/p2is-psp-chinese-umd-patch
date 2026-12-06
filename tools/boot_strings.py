# -*- coding: utf-8 -*-
"""Dump strings around disc0: references in the ISO's BOOT.BIN ELF (at 0x110000)."""
import re

ISO = r"C:\Users\凯梦\.dsh\attachments\v1\files\16\164fc979de23d3732b3eb594569c5f12dabe11db41b855a13f9b1ce9d3b4101e\女神异闻录2罪_完成版_20261116_11.iso"

with open(ISO, 'rb') as f:
    f.seek(0x110000)
    boot = f.read(0x760000 - 0x110000)

print('len', len(boot), 'magic', boot[:4])
import struct
print('ehdr: type=%d machine=0x%04x entry=0x%08x phoff=0x%x shoff=0x%x' % (
    struct.unpack('<H', boot[16:18])[0], struct.unpack('<H', boot[18:20])[0],
    struct.unpack('<I', boot[24:28])[0], struct.unpack('<I', boot[28:32])[0],
    struct.unpack('<I', boot[32:36])[0]))
phnum, = struct.unpack('<H', boot[44:46])
shnum, = struct.unpack('<H', boot[48:50])
print('phnum', phnum, 'shnum', shnum)

pat = re.compile(rb'[\x20-\x7e]{6,}')
res = [(m.start(), m.group().decode('ascii')) for m in pat.finditer(boot)]
print('total ascii strings', len(res))
print('\n--- strings containing disc0 / umd / cpk ---')
for off, s in res:
    if ('disc0' in s) or ('umd' in s.lower()) or ('.cpk' in s.lower()) or s.startswith('ms0'):
        print('0x%06X  %s' % (off, s))
