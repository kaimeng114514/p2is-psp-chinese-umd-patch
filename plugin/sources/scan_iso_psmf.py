# -*- coding: utf-8 -*-
"""Locate PRX modules containing scePsmf/sceMpeg strings inside the JP ISO."""
import struct

ISO = r'D:\ds工作区\p2umd\work\P2IS_JP.ISO'
needles = [b'scePsmfPlayer', b'scePsmf', b'sceMpeg', b'sceVideocodec']
f = open(ISO, 'rb')
size = 0
f.seek(0, 2)
size = f.tell()
print('iso size', size)

# read ISO9660 directory tree: get root dir record
f.seek(16 * 2048)
pvd = f.read(2048)
assert pvd[1:6] == b'CD001', pvd[1:6]
root = pvd[156:156 + 34 + 256]
ext_lba = struct.unpack('<I', root[2:6])[0]
ext_size = struct.unpack('<I', root[10:14])[0]
print('root dir lba', ext_lba, 'size', ext_size)

files = []

def walk(lba, dsize, path):
    f.seek(lba * 2048)
    data = f.read(((dsize + 2047) // 2048) * 2048)
    i = 0
    while i + 33 <= len(data):
        ln = data[i]
        if ln == 0:
            # move to next sector boundary
            i = (i // 2048 + 1) * 2048
            if i >= len(data):
                break
            continue
        rec = data[i:i + ln]
        if len(rec) < 33:
            break
        ext = struct.unpack('<I', rec[2:6])[0]
        sz = struct.unpack('<I', rec[10:14])[0]
        flags = rec[25]
        nlen = rec[32]
        name = rec[33:33 + nlen]
        i += ln
        if name in (b'\x00', b'\x01'):
            continue
        nm = name.decode('latin1')
        full = path + '/' + nm
        if flags & 2:
            walk(ext, sz, full)
        else:
            files.append((full, ext, sz))

walk(ext_lba, ext_size, '')
print('files scanned:', len(files))
hits = []
for full, ext, sz in files:
    if sz > 8 * 1024 * 1024:
        continue
    f.seek(ext * 2048)
    data = f.read(sz)
    for nd in needles:
        if nd in data:
            hits.append((full, ext, sz, nd.decode()))
print('string hits:')
for h in hits:
    print(' ', h)
