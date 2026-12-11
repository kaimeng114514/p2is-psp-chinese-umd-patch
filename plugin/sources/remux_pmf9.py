# -*- coding: utf-8 -*-
"""Remux v9: fixed 2025-byte video PES payload like JP; leftover slots become padding."""
import struct

def build(jp_path, es_path, out_path):
    data = open(jp_path, 'rb').read()
    orig_size = len(data)
    es = open(es_path, 'rb').read()
    hdr = data[:0x800]
    ps = data[0x800:]
    n = len(ps)
    CHUNK = 2025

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

    needed = (len(es) + CHUNK - 1) // CHUNK
    print('slots', video_slots, 'needed', needed, 'es', len(es))
    assert needed <= video_slots

    out = bytearray()
    i = 0
    es_pos = 0
    slot_idx = 0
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
                if slot_idx < needed:
                    take = min(CHUNK, len(es) - es_pos)
                    payload = es[es_pos:es_pos+take]
                    es_pos += take
                    newlen = 3 + opts + len(payload)
                    out += pkt[:4] + struct.pack('>H', newlen) + pkt[6:9+opts] + payload
                else:
                    # leftover video slot -> padding stream, same total size
                    body_len = total - 6
                    if body_len >= 1:
                        out += b'\x00\x00\x01\xBE' + struct.pack('>H', body_len) + b'\x00' * body_len
                slot_idx += 1
            else:
                out += pkt
            i += total
            continue
        j = ps.find(b'\x00\x00\x01', i + 1)
        if j < 0:
            break
        i = j

    TARGET = orig_size - 0x800
    if len(out) < TARGET:
        need = TARGET - len(out)
        while need > 6:
            ch = min(need - 6, 0xFFFF)
            out += b'\x00\x00\x01\xBE' + struct.pack('>H', ch) + b'\x00' * ch
            need = TARGET - len(out)
        if need:
            out += b'\x00' * need
    else:
        out = out[:TARGET]
    hdr2 = bytearray(hdr)
    hdr2[8:12] = struct.pack('>I', 0x800)
    hdr2[12:16] = struct.pack('>I', len(out))
    final = bytes(hdr2) + bytes(out)
    open(out_path, 'wb').write(final)
    print('es_used', es_pos, '/', len(es), 'ps', len(out), 'final', len(final))

build(r'D:\ds工作区\p2umd\work\jp_movies_F0141.pmf',
      r'D:\ds工作区\p2umd\work\cavlc\F0141_final.h264',
      r'D:\ds工作区\p2umd\work\cavlc\F0141_remux9.pmf')
