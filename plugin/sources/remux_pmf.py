# -*- coding: utf-8 -*-
"""Rebuild PMF: keep original PS packet skeleton (audio intact), replace video ES with CAVLC data."""
import struct, os

SRC = r'D:\ds工作区\p2umd\work\cn_movies\F0141.pmf'
NEW_ES = r'D:\ds工作区\p2umd\work\cavlc\F0141.h264'
OUT = r'D:\ds工作区\p2umd\work\cavlc\F0141_remux.pmf'

data = open(SRC, 'rb').read()
hdr = data[:0x800]
ps = data[0x800:]
es = open(NEW_ES, 'rb').read()
print('ps size', len(ps), 'new es size', len(es))

# parse PS into elements: pack headers (verbatim) and PES packets
CHUNK = 2354
i = 0
n = len(ps)
elems = []  # (kind, bytes, id, pts_raw)
es_pos = 0
video_pkts = 0
audio_pkts = 0
while i + 4 <= n:
    if ps[i:i+3] == b'\x00\x00\x01' and ps[i+3] == 0xBA:
        # pack header: MPEG-2 pack is 14 bytes + stuffing
        # find stuffing length from byte 13 (last of base header)
        if i + 14 > n:
            break
        b13 = ps[i+13]
        stuff = b13 & 0x07
        length = 14 + stuff
        elems.append(('pack', ps[i:i+length], 0, None))
        i += length
        continue
    if ps[i:i+3] == b'\x00\x00\x01' and ps[i+3] not in (0xBA, 0xB9):
        pid = ps[i+3]
        if i + 6 > n:
            break
        plen = struct.unpack_from('>H', ps, i+4)[0]
        total = 6 + plen
        if i + total > n:
            total = n - i
        pkt = ps[i:i+total]
        # extract PTS/DTS raw bytes from PES header (byte 7 flags)
        pts_raw = None
        if len(pkt) >= 9:
            flags = pkt[7]
            if flags & 0x80:
                pts_raw = pkt[9:14]
        if pid == 0xE0:
            # replace video payload: keep PES header (6 + 3 + optional 5/10), swap ES part
            base = 6
            if len(pkt) >= base + 3:
                opt = pkt[base+2]
                payload = pkt[base+3+opt:]
                plen_new = min(CHUNK, len(es) - es_pos)
                if plen_new < 0:
                    plen_new = 0
                new_payload = es[es_pos:es_pos+plen_new]
                es_pos += plen_new
                newlen = 3 + opt + len(new_payload)
                if newlen > 0xFFFF:
                    newlen = 0xFFFF
                    new_payload = new_payload[:newlen - 3 - opt]
                    es_pos = es_pos - (plen_new - len(new_payload))
                pkt_new = pkt[:base] + struct.pack('>H', newlen) + pkt[base+2:base+3+opt] + new_payload
                elems.append(('pes', pkt_new, pid, pts_raw))
                video_pkts += 1
            else:
                elems.append(('pes', pkt, pid, pts_raw))
        else:
            elems.append(('pes', pkt, pid, pts_raw))
            if pid == 0xBD:
                audio_pkts += 1
        i += total
        continue
    # resync
    j = ps.find(b'\x00\x00\x01', i+1)
    if j < 0:
        break
    elems.append(('raw', ps[i:j], 0, None))
    i = j

print('elements', len(elems), 'video pkts', video_pkts, 'audio pkts', audio_pkts, 'es consumed', es_pos, '/', len(es))
out_ps = b''.join(e[1] for e in elems)
print('new ps size', len(out_ps))
orig_size = len(data)
hdr = bytearray(hdr)
hdr[8:12] = struct.pack('>I', 0x800)
hdr[12:16] = struct.pack('>I', len(out_ps))
out = bytes(hdr) + out_ps
if len(out) > orig_size:
    print('too big, truncating padding not possible')
    out = out[:orig_size]
else:
    out = out + b'\x00' * (orig_size - len(out))
open(OUT, 'wb').write(out)
print('wrote', OUT, len(out))
