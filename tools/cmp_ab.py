# -*- coding: utf-8 -*-
import hashlib, sys

ISO = r"C:\Users\凯梦\.dsh\attachments\v1\files\16\164fc979de23d3732b3eb594569c5f12dabe11db41b855a13f9b1ce9d3b4101e\女神异闻录2罪_完成版_20261116_11.iso"
A, B = 0x21EE0000, 0x42DB7800
N = 1 << 20

def h(f, off, n=N):
    f.seek(off)
    return hashlib.sha256(f.read(n)).hexdigest()[:16]

with open(ISO, 'rb') as f:
    for rel in (0, 0x100000, 0x4000000, 0x8000000, 0xC000000, 0xE000000, 0xF000000):
        ha, hb = h(f, A + rel), h(f, B + rel)
        print(f'rel=0x{rel:X} A={ha} B={hb} same={ha == hb}')
    # sample a spread of 2048-byte sectors across 250MB
    import random
    random.seed(1)
    same = 0
    tot = 0
    for _ in range(400):
        rel = random.randrange(0, 240 * 1024 * 1024) // 2048 * 2048
        f.seek(A + rel); x = f.read(2048)
        f.seek(B + rel); y = f.read(2048)
        tot += 1
        if x == y:
            same += 1
    print(f'random 2048B sector compare: {same}/{tot} identical')
