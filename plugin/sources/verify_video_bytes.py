# -*- coding: utf-8 -*-
import struct

def video_payloads(path):
    d = open(path, 'rb').read()[0x800:]
    n = len(d)
    i = 0
    out = bytearray()
    while i + 4 <= n:
        if d[i:i+3] == b'\x00\x00\x01' and d[i+3] == 0xBA:
            if i + 14 > n:
                break
            i += 14 + (d[i+13] & 0x07)
            continue
        if d[i:i+3] == b'\x00\x00\x01':
            pid = d[i+3]
            plen = struct.unpack_from('>H', d, i+4)[0]
            total = 6 + plen
            if i + total > n:
                total = n - i
            if pid == 0xE0 and total >= 9:
                opts = d[i+8]
                out += d[i+9+opts:i+total]
            i += total
            continue
        j = d.find(b'\x00\x00\x01', i + 1)
        if j < 0:
            break
        i = j
    return bytes(out)

es = open(r'D:\ds工作区\p2umd\work\cavlc\F0141_final.h264', 'rb').read()
got = video_payloads(r'D:\ds工作区\p2umd\work\cavlc\F0141_remux12.pmf')
print('es len', len(es), 'got len', len(got))
n = min(len(es), len(got))
diff = next((i for i in range(n) if es[i] != got[i]), None)
print('first mismatch at', diff)
if diff is not None:
    print('es :', es[diff-8:diff+24].hex())
    print('got:', got[diff-8:diff+24].hex())
