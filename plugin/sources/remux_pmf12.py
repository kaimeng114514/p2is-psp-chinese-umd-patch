# -*- coding: utf-8 -*-
"""Remux v12: pack-level rebuild; every pack stays exactly 2048 bytes."""
import struct

JP = r'D:\ds工作区\p2umd\work\jp_movies_F0141.pmf'
ES = r'D:\ds工作区\p2umd\work\cavlc\F0141_final.h264'
OUT = r'D:\ds工作区\p2umd\work\cavlc\F0141_remux12.pmf'

data = open(JP, 'rb').read()
orig_size = len(data)
ps = data[0x800:]
es = open(ES, 'rb').read()
hdr = data[:0x800]
PACK = 2048

npacks = len(ps) // PACK
print('packs:', npacks, 'es:', len(es))

out = bytearray()
es_pos = 0
video_packs = 0
for p in range(npacks):
    base = p * PACK
    pack = ps[base:base+PACK]
    if len(pack) < PACK:
        break
    if p == 0:
        out += pack
        continue
    # pack header length
    if pack[0:4] != b'\x00\x00\x01\xba':
        out += pack
        continue
    ph = 14 + (pack[13] & 0x07)
    off = ph
    if off + 6 > PACK:
        out += pack
        continue
    # first PES after pack header
    if pack[off:off+3] != b'\x00\x00\x01':
        out += pack
        continue
    pid = pack[off+3]
    if pid == 0xE0:
        opts = pack[off+8]
        # payload area: rest of pack (may include padding PES if any)
        pay_start = off + 9 + opts
        # JP video packs are exactly 14 + PES(2034)
        plen = struct.unpack_from('>H', pack, off+4)[0]
        pes_total = 6 + plen
        pay_len = pes_total - 9 - opts
        take = min(pay_len, len(es) - es_pos)
        if take < 0:
            take = 0
        if take > 0:
            payload = es[es_pos:es_pos+take]
            es_pos += take
            newlen = 3 + opts + len(payload)
            pes = pack[off:off+4] + struct.pack('>H', newlen) + pack[off+6:off+9+opts] + payload
            # if fewer bytes than before, pad with a trailing padding PES to keep pack size
            pad = PACK - (ph + len(pes))
            assert pad >= 0, pad
            pack_new = pack[:ph] + pes
            if pad > 0:
                if pad >= 6:
                    body = pad - 6
                    pack_new += b'\x00\x00\x01\xBE' + struct.pack('>H', body) + b'\xFF' * body
                else:
                    pack_new += b'\x00' * pad
            out += pack_new
            video_packs += 1
        else:
            # convert this pack into pure padding
            body = PACK - ph - 6
            out += pack[:ph] + b'\x00\x00\x01\xBE' + struct.pack('>H', body) + b'\xFF' * body
        continue
    out += pack

print('es used', es_pos, '/', len(es), 'video packs rewritten', video_packs)

# align to original size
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

# validate alignment
bad = 0
k = 0
while True:
    k = out.find(b'\x00\x00\x01\xBA', k)
    if k < 0:
        break
    if k % PACK != 0:
        bad += 1
    k += 4
print('alignment errors:', bad)

hdr2 = bytearray(hdr)
hdr2[8:12] = struct.pack('>I', 0x800)
hdr2[12:16] = struct.pack('>I', len(out))
final = bytes(hdr2) + bytes(out)
open(OUT, 'wb').write(final)
print('wrote', OUT, len(final))
