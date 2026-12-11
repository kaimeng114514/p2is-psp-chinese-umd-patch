# -*- coding: utf-8 -*-
"""Remux v13: generic pack rebuild; replace every video PES payload at component level."""
import struct

JP = r'D:\ds工作区\p2umd\work\jp_movies_F0141.pmf'
ES = r'D:\ds工作区\p2umd\work\cavlc\F0141_final.h264'
OUT = r'D:\ds工作区\p2umd\work\cavlc\F0141_remux13.pmf'

data = open(JP, 'rb').read()
orig_size = len(data)
ps = data[0x800:]
es = open(ES, 'rb').read()
hdr = data[:0x800]
PACK = 2048
npacks = len(ps) // PACK
print('packs', npacks, 'es', len(es))

es_pos = 0
out = bytearray()
video_pes_done = 0

for p in range(npacks):
    base = p * PACK
    pack = ps[base:base+PACK]
    if len(pack) < PACK:
        break
    if pack[0:4] != b'\x00\x00\x01\xba':
        out += pack
        continue
    ph = 14 + (pack[13] & 0x07)
    i = ph
    comps = bytearray(pack[:ph])
    if p == 0:
        # system header: 00 00 01 BB <len> + payload
        if pack[i:i+3] == b'\x00\x00\x01' and pack[i+3] == 0xBB:
            slen = struct.unpack_from('>H', pack, i+4)[0]
            total = 6 + slen
            comps += pack[i:i+total]
            i += total
    while i + 6 <= PACK:
        if pack[i:i+3] != b'\x00\x00\x01':
            break
        pid = pack[i+3]
        plen = struct.unpack_from('>H', pack, i+4)[0]
        total = 6 + plen
        if i + total > PACK:
            total = PACK - i
        if pid == 0xE0 and total >= 9:
            opts = pack[i+8]
            pay_len = total - 9 - opts
            take = min(pay_len, len(es) - es_pos)
            if take < 0:
                take = 0
            payload = es[es_pos:es_pos+take]
            es_pos += take
            newlen = 3 + opts + len(payload)
            pes = pack[i:i+4] + struct.pack('>H', newlen) + pack[i+6:i+9+opts] + payload
            if len(pes) < total:
                # pad with trailing padding PES within same pack
                need = total - len(pes)
                if need >= 6:
                    body = need - 6
                    pes += b'\x00\x00\x01\xBE' + struct.pack('>H', body) + b'\xFF' * body
                else:
                    pes += b'\x00' * need
            comps += pes
            video_pes_done += 1
        else:
            comps += pack[i:i+total]
        i += total
    # fill to pack size
    if len(comps) < PACK:
        need = PACK - len(comps)
        if need >= 6:
            body = need - 6
            comps += b'\x00\x00\x01\xBE' + struct.pack('>H', body) + b'\xFF' * body
        else:
            comps += b'\x00' * need
    out += bytes(comps[:PACK])

print('es used', es_pos, '/', len(es), 'video pes replaced', video_pes_done)

bad = 0
k = 0
while True:
    k = out.find(b'\x00\x00\x01\xBA', k)
    if k < 0:
        break
    if k % PACK != 0:
        bad += 1
    k += 4
print('alignment errors', bad, 'out len', len(out))

TARGET = orig_size - 0x800
if len(out) < TARGET:
    need = TARGET - len(out)
    while need >= PACK:
        body = PACK - 14 - 6
        out += b'\x00\x00\x01\xBA\x44\x00\x04\x00\x04\x01\x00\x03\xF8'
        out += b'\x00\x00\x01\xBE' + struct.pack('>H', body) + b'\xFF' * body
        need = TARGET - len(out)
    if need:
        out += b'\x00' * need
else:
    out = out[:TARGET]

hdr2 = bytearray(hdr)
hdr2[8:12] = struct.pack('>I', 0x800)
hdr2[12:16] = struct.pack('>I', len(out))
open(OUT, 'wb').write(bytes(hdr2) + bytes(out))
print('wrote', OUT, len(out)+0x800)
