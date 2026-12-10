# -*- coding: utf-8 -*-
"""Analyze PS structure of the original PMF: pack overhead, audio payload, video payload."""
import struct

SRC = r'D:\ds工作区\p2umd\work\cn_movies\F0141.pmf'
data = open(SRC, 'rb').read()
ps = data[0x800:]
n = len(ps)
i = 0
pack_bytes = 0
audio_payload = 0
video_payload = 0
audio_pkts = 0
video_pkts = 0
other = 0
while i + 4 <= n:
    if ps[i:i+3] == b'\x00\x00\x01' and ps[i+3] == 0xBA:
        if i + 14 > n:
            break
        stuff = ps[i+13] & 0x07
        ln = 14 + stuff
        pack_bytes += ln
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
        if pid == 0xE0 and len(ps[i:i+total]) >= 9:
            opt = ps[i+8]
            video_payload += max(0, total - 9 - opt)
            video_pkts += 1
        elif pid == 0xBD and len(ps[i:i+total]) >= 9:
            opt = ps[i+8]
            audio_payload += max(0, total - 9 - opt)
            audio_pkts += 1
        else:
            other += total
        i += total
        continue
    j = ps.find(b'\x00\x00\x01', i + 1)
    if j < 0:
        break
    other += j - i
    i = j

total = len(ps)
print('ps total       %10d' % total)
print('pack headers   %10d (%.1f%%)' % (pack_bytes, 100.0*pack_bytes/total))
print('video payload  %10d (%.1f%%) pkts=%d' % (video_payload, 100.0*video_payload/total, video_pkts))
print('audio payload  %10d (%.1f%%) pkts=%d' % (audio_payload, 100.0*audio_payload/total, audio_pkts))
print('other          %10d' % other)
budget = total - pack_bytes - audio_payload - other
print('video budget   %10d bytes -> %.0f kbps for 96s' % (budget, budget*8/96/1000))
