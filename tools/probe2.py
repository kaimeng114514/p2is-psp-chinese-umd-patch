# -*- coding: utf-8 -*-
"""Extract PARAM.SFO, BOOT.BIN, datapack.bin from the CN ISO and analyze."""
import struct, re, sys, os

ISO = r"C:\Users\凯梦\.dsh\attachments\v1\files\16\164fc979de23d3732b3eb594569c5f12dabe11db41b855a13f9b1ce9d3b4101e\女神异闻录2罪_完成版_20261116_11.iso"
OUT = r"D:\ds工作区\p2umd\extract"
os.makedirs(OUT, exist_ok=True)

def read(off, size):
    with open(ISO, 'rb') as f:
        f.seek(off)
        return f.read(size)

def parse_sfo(data):
    assert data[:4] == b'\x00PSF'
    ver, off_key, off_val, count = struct.unpack('<4I', data[4:20])
    out = {}
    for i in range(count):
        e = off_key + i * 16
        koff, kfmt, klen, kmax, doff = struct.unpack('<HHIII', data[e:e+16])
        key = data[off_key + koff:].split(b'\x00')[0].decode('latin1')
        raw = data[off_val + doff: off_val + doff + klen]
        if kfmt == 0x0204:
            val = raw.split(b'\x00')[0].decode('utf-8', 'replace')
        elif kfmt == 0x0404:
            val = struct.unpack('<I', raw.ljust(4, b'\x00')[:4])[0]
        else:
            val = raw.hex()
        out[key] = val
    return out

sfo = parse_sfo(read(56512 * 2048, 560))
print('=== PARAM.SFO ===')
for k, v in sfo.items():
    print(f'  {k} = {v!r}')

boot = read(56816 * 2048, 6554584)
open(os.path.join(OUT, 'BOOT.BIN'), 'wb').write(boot)
print('\nBOOT.BIN magic:', boot[:4], 'elf class:', boot[4], 'machine: 0x%04x' % struct.unpack('<H', boot[18:20])[0])
print('BOOT.BIN entry: 0x%08x' % struct.unpack('<I', boot[24:28])[0])

def scan(data, words, ctx=60):
    for w in words:
        for m in re.finditer(re.escape(w), data):
            s = max(0, m.start() - ctx); e = min(len(data), m.end() + ctx)
            chunk = data[s:e]
            printable = ''.join(chr(c) if 32 <= c < 127 else '.' for c in chunk)
            print(f'  [0x{m.start():06X}] {printable}')

print('\n=== BOOT.BIN: disc0 / umd / cpk / ms0 refs ===')
scan(boot, [b'disc0', b'umd0', b'.cpk', b'.CPK', b'ms0:', b'sce_lbn', b'P2PT', b'USRDIR', b'PACK'])

dp = read(277904 * 2048, 75440)
open(os.path.join(OUT, 'datapack.bin'), 'wb').write(dp)
print('\n=== datapack.bin head ===')
print(dp[:256].hex(' '))
print('strings:')
scan(dp, [b'disc0', b'ms0:', b'.cpk', b'P2PT', b'USRDIR', b'PATCH', b'patch'])
