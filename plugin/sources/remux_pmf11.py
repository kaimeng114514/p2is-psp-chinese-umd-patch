# -*- coding: utf-8 -*-
"""Remux v11: keep packs exactly 2048 bytes (payload = 2025 - opts)."""
import struct

JP = r'D:\ds工作区\p2umd\work\jp_movies_F0141.pmf'
ES = r'D:\ds工作区\p2umd\work\cavlc\F0141_final.h264'
OUT = r'D:\ds工作区\p2umd\work\cavlc\F0141_remux11.pmf'

data = open(JP, 'rb').read()
orig_size = len(data)
es = open(ES, 'rb').read()
hdr = data[:0x800]
ps = data[0x800:]
n = len(ps)

out = bytearray()
i = 0
es_pos = 0
used = 0
while i + 4 <= n:
    if ps[i:i+3] == b'\x00\x00\x01' and ps[i+3] == 0xBA:
        if i + 14 > n:
            break
        ln = 14 + (ps[i+13] & 0x07)
        out += ps[i:i+ln]
        i += ln
        continue
    if ps[i:i+3] == b'\x00\x00\x01':
        pid = ps[i+3]
        plen = struct.unpack_from('>H', ps, i+4)[0]
        total = 6 + plen
        if i + total > n:
            total = n - i
        pkt = ps[i:i+total]
        if pid == 0xE0 and len(pkt) >= 9:
            opts = pkt[8]
            cap = 2025 - opts
            take = min(cap, len(es) - es_pos)
            if take < 0:
                take = 0
            payload = es[es_pos:es_pos+take]
            es_pos += take
            if take > 0:
                newlen = 3 + opts + len(payload)
                out += pkt[:4] + struct.pack('>H', newlen) + pkt[6:9+opts] + payload
                used += 1
            else:
                # leftover slot -> padding PES, same total size
                body = total - 6
                out += b'\x00\x00\x01\xBE' + struct.pack('>H', body) + b'\xFF' * body
        else:
            out += pkt
        i += total
        continue
    j = ps.find(b'\x00\x00\x01', i + 1)
    if j < 0:
        break
    i = j

print('es used', es_pos, '/', len(es), 'video slots used', used, 'ps', len(out))

# validate pack alignment
bad = 0
k = 0
while True:
    k = out.find(b'\x00\x00\x01\xBA', k)
    if k < 0:
        break
    if k % 2048 != 0:
        bad += 1
    k += 4
print('pack alignment errors:', bad)

TARGET = orig_size - 0x800
if len(out) < TARGET:
    need = TARGET - len(out)
    # append whole 2048 packs of padding
    while need >= 2048:
        body = 2048 - 14 - 6
        out += b'\x00\x00\x01\xBA\x44\x00\x04\x00\x04\x01\x00\x03\xF8'
        out += b'\x00\x00\x01\xBE' + struct.pack('>H', body) + b'\xFF' * body
        need = TARGET - len(out)
    if need:
        out += b'\x00' * need
hdr2 = bytearray(hdr)
hdr2[8:12] = struct.pack('>I', 0x800)
hdr2[12:16] = struct.pack('>I', len(out))
final = bytes(hdr2) + bytes(out)
open(OUT, 'wb').write(final)
print('wrote', OUT, len(final))
