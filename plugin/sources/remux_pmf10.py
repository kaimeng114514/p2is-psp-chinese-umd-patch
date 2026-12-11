# -*- coding: utf-8 -*-
"""Remux v10: pad our AUs to JP per-AU sizes, then swap video payload bytes in JP file."""
import struct

JP = r'D:\ds工作区\p2umd\work\jp_movies_F0141.pmf'
OURS = r'D:\ds工作区\p2umd\work\cavlc\F0141_final.h264'
OUT = r'D:\ds工作区\p2umd\work\cavlc\F0141_remux10.pmf'

def nals_with_offsets(data):
    """Return list of (start_code_pos, nal_type, next_pos)."""
    starts = []
    i = 0
    n = len(data)
    while True:
        j = data.find(b'\x00\x00\x01', i)
        if j < 0:
            break
        starts.append(j)
        i = j + 3
    out = []
    for k, s in enumerate(starts):
        e = starts[k+1] if k + 1 < len(starts) else n
        out.append((s, data[s+3] & 0x1F, e))
    return out

def aus(data):
    """Split Annex-B ES into access units starting at AUD (type 9)."""
    nals = nals_with_offsets(data)
    idxs = [s for s, t, e in nals if t == 9]
    if not idxs:
        return [data]
    result = []
    for k, s in enumerate(idxs):
        e = idxs[k+1] if k + 1 < len(idxs) else len(data)
        result.append(data[s:e])
    # leading bytes before first AUD (if any) get attached to first AU
    if idxs[0] > 0:
        result[0] = data[:idxs[0]] + result[0]
    return result

jp = open(JP, 'rb').read()
jp_es = open(r'D:\ds工作区\p2umd\work\cavlc\F0141_jp_ff.h264', 'rb').read()
ours_es = open(OURS, 'rb').read()

jp_au = aus(jp_es)
our_au = aus(ours_es)
print('JP AUs:', len(jp_au), 'ours AUs:', len(our_au))
print('JP total:', sum(len(a) for a in jp_au), 'ours total:', sum(len(a) for a in our_au))

if len(jp_au) != len(our_au):
    print('AU count mismatch! abort')
    raise SystemExit(1)

# pad ours to JP sizes
padded = bytearray()
bigger = 0
for i, (a, b) in enumerate(zip(jp_au, our_au)):
    if len(b) > len(a):
        bigger += 1
        if bigger <= 5:
            print('AU %d bigger: ours=%d jp=%d' % (i, len(b), len(a)))
        a_use = b[:len(a)]
        padded += a_use
        continue
    pad = len(a) - len(b)
    padded += b
    if pad > 0:
        # filler NAL: 00 00 01 0C <pad-4 bytes 0xFF> ; keep >=4 bytes
        while pad > 0:
            if pad >= 4:
                chunk = min(pad - 4, 0xFFF0)
                padded += b'\x00\x00\x01\x0C' + b'\xFF' * chunk
                pad -= 4 + chunk
            else:
                padded += b'\x00' * pad
                pad = 0
print('AUs bigger than JP:', bigger, 'padded total:', len(padded), 'target:', len(jp_es))

if len(padded) != len(jp_es):
    print('size mismatch', len(padded), len(jp_es))
    raise SystemExit(1)

# now swap into JP file: video PES payloads in order
data = bytearray(jp)
ps_off = 0x800
i = ps_off
n = len(data)
es_pos = 0
count = 0
while i + 4 <= n:
    if data[i:i+3] == b'\x00\x00\x01' and data[i+3] == 0xBA:
        if i + 14 > n:
            break
        i += 14 + (data[i+13] & 0x07)
        continue
    if data[i:i+3] == b'\x00\x00\x01':
        pid = data[i+3]
        plen = struct.unpack_from('>H', data, i+4)[0]
        total = 6 + plen
        if i + total > n:
            total = n - i
        if pid == 0xE0 and total >= 9:
            opts = data[i+8]
            pay_start = i + 9 + opts
            pay_len = total - 9 - opts
            data[pay_start:pay_start+pay_len] = padded[es_pos:es_pos+pay_len]
            es_pos += pay_len
            count += 1
        i += total
        continue
    j = data.find(b'\x00\x00\x01', i + 1)
    if j < 0:
        break
    i = j
print('packets replaced:', count, 'es consumed:', es_pos)
open(OUT, 'wb').write(bytes(data))
print('wrote', OUT, len(data))
