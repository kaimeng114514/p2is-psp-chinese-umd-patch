# -*- coding: utf-8 -*-
"""Inject JP-style SEI NALs into our ES: buffering_period at IDR, pic_timing per AU,
recovery_point at chunk starts (every CHUNK_N AUs)."""
import os
import sys

JP_ES = r'D:\ds工作区\p2umd\work\cavlc\F0141_jp_ff.h264'
OURS = r'D:\ds工作区\p2umd\work\cavlc\F0141_final.h264'
OUT = r'D:\ds工作区\p2umd\work\cavlc\F0141_sei.h264'
CHUNK_N = 45


def split_nals(data):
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
        e = starts[k + 1] if k + 1 < len(starts) else n
        out.append((s, data[s:e]))
    return out


def sei_payload_types(nal):
    p = 4  # 00 00 01 + header byte
    types = []
    while p < len(nal) - 1:
        t = 0
        while nal[p] == 0xFF:
            t += 255
            p += 1
        t += nal[p]
        p += 1
        sz = 0
        while nal[p] == 0xFF:
            sz += 255
            p += 1
        sz += nal[p]
        p += 1
        types.append(t)
        if p + sz > len(nal):
            break
        p += sz
    return tuple(types)


def aus_with_nals(path):
    data = open(path, 'rb').read()
    nals = split_nals(data)
    auds = [s for s, n in nals if (n[3] & 0x1F) == 9]
    result = []
    for k, s in enumerate(auds):
        e = auds[k + 1] if k + 1 < len(auds) else len(data)
        au_nals = [n for st, n in nals if s <= st < e]
        result.append(au_nals)
    return result


def strip_start_code(nal):
    # nal includes 00 00 01 prefix
    return nal


jp_aus = aus_with_nals(JP_ES)
our_aus = aus_with_nals(OURS)
print('jp aus', len(jp_aus), 'our aus', len(our_aus))

# collect JP SEI by type per AU
jp_bp = None      # buffering_period sample (9 bytes payload)
jp_pt = []        # pic_timing SEI list per AU (two NALs)
jp_rp = None      # recovery point sample
for nals in jp_aus:
    seis = [n for n in nals if (n[3] & 0x1F) == 6]
    pts = []
    for n in seis:
        t = sei_payload_types(n)
        if t == (0,) and jp_bp is None:
            jp_bp = n
        elif t == (1, 1):
            pts.append(n)
        elif t == (6,) and jp_rp is None:
            jp_rp = n
    jp_pt.append(pts)

# some AU may miss pic_timing; fill from nearest
fallback = next(p for p in jp_pt if p)
for i in range(len(jp_pt)):
    if not jp_pt[i]:
        jp_pt[i] = fallback

out = bytearray()
added_bp = added_pt = added_rp = 0
for i, nals in enumerate(our_aus):
    if i >= len(jp_pt):
        jp_pt.append(fallback)
    # keep AUD first
    aud = [n for n in nals if (n[3] & 0x1F) == 9]
    rest = [n for n in nals if (n[3] & 0x1F) != 9]
    is_idr = any((n[3] & 0x1F) == 5 for n in rest)
    out += aud[0]
    if is_idr and jp_bp is not None:
        out += jp_bp
        added_bp += 1
    for n in jp_pt[i]:
        out += n
        added_pt += 1
    if jp_rp is not None and i % CHUNK_N == 0:
        out += jp_rp
        added_rp += 1
    for n in rest:
        out += n

open(OUT, 'wb').write(bytes(out))
print('wrote', OUT, len(out), 'bp', added_bp, 'pt', added_pt, 'rp', added_rp)
