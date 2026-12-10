# -*- coding: utf-8 -*-
"""Remux v4: MPEG-2 PS video (PID patched E2->E0) + CN audio, merged by PTS."""
import struct

SRC = r'D:\ds工作区\p2umd\work\cn_movies\F0141.pmf'
VID = r'D:\ds工作区\p2umd\work\cavlc\F0141.vob'
OUT = r'D:\ds工作区\p2umd\work\cavlc\F0141_remux4.pmf'

def parse_ps(buf):
    n = len(buf)
    i = 0
    packs = []
    pes = []
    while i + 4 <= n:
        if buf[i:i+3] == b'\x00\x00\x01' and buf[i+3] == 0xBA:
            if i + 14 > n:
                break
            stuff = buf[i+13] & 0x07
            ln = 14 + stuff
            packs.append(buf[i:i+ln])
            i += ln
            continue
        if buf[i:i+3] == b'\x00\x00\x01':
            pid = buf[i+3]
            if i + 6 > n:
                break
            plen = struct.unpack_from('>H', buf, i+4)[0]
            total = 6 + plen
            if i + total > n:
                total = n - i
            pkt = buf[i:i+total]
            pts = None
            if len(pkt) >= 14 and (pkt[7] & 0x80):
                b = pkt[9:14]
                pts = (((b[0] >> 1) & 0x07) << 30) | (b[1] << 22) | (((b[2] >> 1) & 0x7F) << 15) | (b[3] << 7) | (b[4] >> 1)
            pes.append((pid, pkt, pts))
            i += total
            continue
        j = buf.find(b'\x00\x00\x01', i + 1)
        if j < 0:
            break
        i = j
    return packs, pes

data = open(SRC, 'rb').read()
orig_size = len(data)
hdr = bytearray(data[:0x800])
packs_cn, pes_cn = parse_ps(data[0x800:])
vid = bytearray(open(VID, 'rb').read())
# patch PES start codes: 00 00 01 E2 -> 00 00 01 E0
k = 0
patched = 0
while True:
    k = vid.find(b'\x00\x00\x01\xE2', k)
    if k < 0:
        break
    vid[k+3] = 0xE0
    patched += 1
    k += 4
print('patched video PES ids:', patched)
packs_v, pes_v = parse_ps(bytes(vid))

audio = [(pts, pkt) for pid, pkt, pts in pes_cn if pid == 0xBD]
video = [(pts, pkt) for pid, pkt, pts in pes_v if pid == 0xE0]
extra = [(pts, pkt) for pid, pkt, pts in pes_cn if pid in (0xBB, 0xBF)]
print('audio', len(audio), 'video', len(video), 'extra', len(extra))
if video and audio:
    print('video pts', video[0][0], video[-1][0], 'audio pts', audio[0][0], audio[-1][0])

allp = [(p or 0, k, pkt) for k, lst in (('a', audio), ('v', video), ('x', extra)) for p, pkt in lst]
allp.sort(key=lambda t: (t[0], 0 if t[1] == 'v' else 1))
packhdr = packs_cn[0] if packs_cn else b'\x00\x00\x01\xba\x44\x00\x04\x00\x04\x01\x00\x03\xf8'
out = bytearray()
for pts, kind, pkt in allp:
    out += packhdr
    out += pkt
print('ps built', len(out))
TARGET = orig_size - 0x800
if len(out) > TARGET:
    print('too big by', len(out) - TARGET)
    out = out[:TARGET]
else:
    need = TARGET - len(out)
    while need > 6:
        ch = min(need - 6, 0xFFFF)
        out += b'\x00\x00\x01\xBE' + struct.pack('>H', ch) + b'\x00' * ch
        need = TARGET - len(out)
    if need:
        out += b'\x00' * need
hdr[8:12] = struct.pack('>I', 0x800)
hdr[12:16] = struct.pack('>I', len(out))
final = bytes(hdr) + bytes(out)
final = final[:orig_size] + b'\x00' * max(0, orig_size - len(final))
open(OUT, 'wb').write(final)
print('wrote', OUT, len(final))
