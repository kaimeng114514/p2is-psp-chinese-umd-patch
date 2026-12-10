# -*- coding: utf-8 -*-
"""Remux v5: use JP PMF (hardware-validated structure) as skeleton, replace video ES only."""
import struct

JP = r'D:\ds工作区\p2umd\work\jp_movies_F0141.pmf'
ES = r'D:\ds工作区\p2umd\work\cavlc\F0141_jp.h264'
OUT = r'D:\ds工作区\p2umd\work\cavlc\F0141_remux_jp_es.pmf'

data = bytearray(open(JP, 'rb').read())
orig_size = len(data)
es = open(ES, 'rb').read()
hdr = bytes(data[:0x800])

# first pass: count video packets
ps = data[0x800:]
n = len(ps)
i = 0
video_slots = 0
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
        if pid == 0xE0:
            video_slots += 1
        i += total
        continue
    j = ps.find(b'\x00\x00\x01', i + 1)
    if j < 0:
        break
    i = j

chunk = (len(es) + video_slots - 1) // video_slots
print('video slots', video_slots, 'chunk', chunk, 'es', len(es))

# second pass: rebuild
out = bytearray()
i = 0
es_pos = 0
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
        if i + 6 > n:
            break
        plen = struct.unpack_from('>H', ps, i+4)[0]
        total = 6 + plen
        if i + total > n:
            total = n - i
        pkt = ps[i:i+total]
        if pid == 0xE0 and len(pkt) >= 9:
            opts = pkt[8]
            take = min(chunk, len(es) - es_pos)
            if take < 0:
                take = 0
            payload = es[es_pos:es_pos+take]
            es_pos += take
            newlen = 3 + opts + len(payload)
            if newlen > 0xFFFF:
                payload = payload[:0xFFFF-3-opts]
                newlen = 0xFFFF
            out += pkt[:6] + struct.pack('>H', newlen) + pkt[6:9+opts] + payload
        else:
            out += pkt
        i += total
        continue
    j = ps.find(b'\x00\x00\x01', i + 1)
    if j < 0:
        break
    i = j

print('video consumed', es_pos, '/', len(es), 'ps built', len(out))
TARGET = orig_size - 0x800
if len(out) < TARGET:
    need = TARGET - len(out)
    while need > 6:
        ch = min(need - 6, 0xFFFF)
        out += b'\x00\x00\x01\xBE' + struct.pack('>H', ch) + b'\x00' * ch
        need = TARGET - len(out)
    if need > 0:
        out += b'\x00' * need
elif len(out) > TARGET:
    print('WARNING: too big by', len(out) - TARGET)
    out = out[:TARGET]

final = bytearray(hdr) + bytes(out)
hdr2 = bytearray(final[:0x800])
hdr2[8:12] = struct.pack('>I', 0x800)
hdr2[12:16] = struct.pack('>I', len(out))
final = hdr2 + bytes(out)
final = final[:orig_size] + b'\x00' * max(0, orig_size - len(final))
open(OUT, 'wb').write(bytes(final))
print('wrote', OUT, len(final))
