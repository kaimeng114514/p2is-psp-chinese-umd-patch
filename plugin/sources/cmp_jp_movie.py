# -*- coding: utf-8 -*-
"""Compare JP ISO movie F0141 with CN one."""
import struct

JP = r'D:\ds工作区\p2umd\work\P2IS_JP.ISO'
LBA = 0x76C60
SIZE = 0x2AD1800
f = open(JP, 'rb')
f.seek(LBA * 2048)
hdr = f.read(0x800)
print('JP F0141 header:', hdr[:16].hex())
f.seek(LBA * 2048 + 0x800)
ps_head = f.read(32)
print('JP ps first 32:', ps_head.hex())
f.close()

CN = r'D:\ds工作区\p2umd\work\cn_movies\F0141.pmf'
d = open(CN, 'rb').read()
print('CN header:', d[:16].hex())
print('CN ps first 32:', d[0x800:0x820].hex())
print()
print('JP streamSize:', struct.unpack('>I', hdr[12:16])[0])
print('CN streamSize:', struct.unpack('>I', d[12:16])[0])
print('JP file size:', SIZE)

# full JP movie extraction to work dir for analysis
f = open(JP, 'rb')
f.seek(LBA * 2048)
jp = f.read(SIZE)
f.close()
open(r'D:\ds工作区\p2umd\work\jp_movies_F0141.pmf', 'wb').write(jp)
print('extracted JP movie', len(jp))
