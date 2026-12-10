# -*- coding: utf-8 -*-
"""Rebuild PMF: original audio + CAVLC video, dropping original padding (0xBE), re-pad to size."""
import struct

SRC = r'D:\ds工作区\p2umd\work\cn_movies\F0141.pmf'
NEW_ES = r'D:\ds工作区\p2umd\work\cavlc\F0141.h264'
OUT = r'D:\ds工作区\p2umd\work\cavlc\F0141_remux.pmf'

data = open(SRC, 'rb').read()
orig_size = len(data)
hdr = data[:0x800]
ps = data[0x800:]
TARGET = orig_size - 0x800
es = open(NEW_ES, 'rb').read()

n = len(ps)
i = 0
es_pos = 0
out = bytearray()
video_slots = 0
audio_bytes = 0
pad_slots = 0
while i + 4 <= n:
    if ps[i:i+3] == b'\x00\x00\x01' and ps[i+3] == 0xBA:
        if i + 14 > n:
            break
        stuff = ps[i+13] & 0x07
        ln = 14 + stuff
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
        if pid == 0xE0:
            video_slots += 1
        elif pid == 0xBE:
            pad_slots += 1
        elif pid == 0xBD:
            out += pkt
            audio_bytes += total
        elif pid in (0xBB, 0xBF):
            out += pkt
        i += total
        continue
    j = ps.find(b'\x00\x00\x01', i + 1)
    if j < 0:
        break
    i = j

# We cannot know slot sizes after skipping; rebuild video packets referencing original PES headers.
# Second pass: build skeleton again, now emitting video packets at their original positions.
i = 0
out = bytearray()
es_pos = 0
# chunk size distribution: even split across video slots
chunk = (len(es) + video_slots - 1) // video_slots if video_slots else 0
print('video slots', video_slots, 'chunk', chunk, 'es', len(es))
while i + 4 <= n:
    if ps[i:i+3] == b'\x00\x00\x01' and ps[i+3] == 0xBA:
        if i + 14 > n:
            break
        stuff = ps[i+13] & 0x07
        ln = 14 + stuff
        if i + ln > n:
            break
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
            payload = es[es_pos:es_pos + take]
            es_pos += take
            newlen = 3 + opts + len(payload)
            if newlen > 0xFFFF:
                payload = payload[:0xFFFF - 3 - opts]
                newlen = 0xFFFF
            out += pkt[:6] + struct.pack('>H', newlen) + pkt[6:9+opts] + payload
        elif pid in (0xBD, 0xBB, 0xBF):
            out += pkt
        # skip 0xBE padding
        i += total
        continue
    j = ps.find(b'\x00\x00\x01', i + 1)
    if j < 0:
        break
    i = j

print('video consumed', es_pos, '/', len(es))
print('ps built', len(out), 'target', TARGET)
# re-pad with 0xBE padding packets to reach target size
pad_needed = TARGET - len(out)
while pad_needed > 0:
    chunk_pad = min(pad_needed - 6, 0xFFFF)
    if chunk_pad <= 0:
        out += b'\x00' * pad_needed
        pad_needed = 0
        break
    out += b'\x00\x00\x01\xBE' + struct.pack('>H', chunk_pad) + b'\x00' * chunk_pad
    pad_needed = TARGET - len(out)
print('final ps', len(out))

hdr = bytearray(hdr)
hdr[8:12] = struct.pack('>I', 0x800)
hdr[12:16] = struct.pack('>I', len(out))
final = bytes(hdr) + bytes(out)
final = final[:orig_size] + b'\x00' * max(0, orig_size - len(final))
open(OUT, 'wb').write(final)
print('wrote', OUT, len(final))
