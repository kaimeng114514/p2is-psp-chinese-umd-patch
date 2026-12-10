# -*- coding: utf-8 -*-
"""Extract video ES from a PMF PS stream."""
import struct, sys

def extract_es(path, out):
    data = open(path, 'rb').read()
    ps = data[0x800:]
    n = len(ps)
    i = 0
    es = bytearray()
    while i + 4 <= n:
        if ps[i:i+3] == b'\x00\x00\x01' and ps[i+3] == 0xBA:
            if i + 14 > n:
                break
            i += 14 + (ps[i+13] & 0x07)
            continue
        if ps[i:i+3] == b'\x00\x00\x01':
            pid = ps[i+3]
            if i + 6 > n:
                break
            plen = struct.unpack_from('>H', ps, i+4)[0]
            total = 6 + plen
            if i + total > n:
                total = n - i
            pkt = ps[i:i+total]
            if pid == 0xE0 and len(pkt) >= 9:
                opts = pkt[8]
                es += pkt[9+opts:]
            i += total
            continue
        j = ps.find(b'\x00\x00\x01', i + 1)
        if j < 0:
            break
        i = j
    open(out, 'wb').write(bytes(es))
    print('wrote', out, len(es))

extract_es(r'D:\ds工作区\p2umd\work\cn_movies\F0141.pmf', r'D:\ds工作区\p2umd\work\cavlc\F0141_cn.h264')
