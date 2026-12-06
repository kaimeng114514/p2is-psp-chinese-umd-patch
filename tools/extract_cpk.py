# -*- coding: utf-8 -*-
"""Extract JP (CPK-A) and CN (CPK-B) CPK blobs from the CN ISO."""
import hashlib, os, sys

ISO = r"C:\Users\凯梦\.dsh\attachments\v1\files\16\164fc979de23d3732b3eb594569c5f12dabe11db41b855a13f9b1ce9d3b4101e\女神异闻录2罪_完成版_20261116_11.iso"
OUT = r"D:\ds工作区\p2umd\cpk"

JOBS = [
    ('P2PT_ALL_jp.cpk', 0x21EE0000, 249856176),
    ('P2PT_ALL_cn.cpk', 0x42DB7800, 253613232),
]

os.makedirs(OUT, exist_ok=True)
with open(ISO, 'rb') as f:
    for name, off, size in JOBS:
        dst = os.path.join(OUT, name)
        f.seek(off)
        h = hashlib.sha256()
        written = 0
        with open(dst, 'wb') as g:
            while written < size:
                chunk = f.read(min(1 << 20, size - written))
                if not chunk:
                    break
                g.write(chunk)
                h.update(chunk)
                written += len(chunk)
        print(f'{name}: {written:,} bytes sha256={h.hexdigest()[:16]}')
