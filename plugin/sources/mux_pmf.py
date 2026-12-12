# -*- coding: utf-8 -*-
"""
PSMF (PSP movie PMF) muxer: dual-stream H.264 video + ATRAC3+ audio.

Rebuilds the PS stream from scratch (strict 2048-byte packs):
  pack = 14-byte MPEG-2 pack header
         [+ 18-byte system header, pack 0 only]
         [+ 0xBF private-stream-2 PES with AU-size index, first pack of chunk]
         + one 0xE0 video PES  (payload = 2025 - PES_hdr_len - extras)
         [+ trailing 0xBE padding PES]
  audio = 0xBD PES packets copied verbatim from the JP reference, each in its
          own pack, interleaved by PTS.
  chunks = IDR GOPs.  Video PTS = 90000 + 3003*i; PTS+DTS on every chunk's
  first PES (flags 0xC1 + 0x1E6050 extension) and every >=16 frames after
  (flags 0xC0).  A stamped PES always starts exactly at an AU boundary, so the
  timestamp cannot be attributed to an in-progress frame; this keeps the
  written PTS/DTS strictly increasing.  Remaining packs are 0xBE padding packs.

Only stdlib. Usage:
  py -3 mux_pmf.py [--jp JP] [--es ES] [--out OUT]
"""
import struct
import sys
import json

JP = r'D:\ds工作区\p2umd\work\jp_movies_F0141.pmf'
ES = r'D:\ds工作区\p2umd\work\cavlc\F0141_final.h264'
OUT = r'D:\ds工作区\p2umd\work\cavlc\F0141_remux_final.pmf'

TICKS_PER_FRAME = 3003
FIRST_PTS = 90000
PACK = 2048
PHDR = 14
SYS_HEADER = bytes.fromhex('000001bb000c80c35180f07fb9e050bde008')
PES_EXT_PSTD = bytes.fromhex('1e6050')
PACK_TAIL = bytes.fromhex('0186a3f8')      # mux_rate 25000, stuffing 0
SCR0 = 9044236                              # JP pack 0 SCR (27 MHz units)
STAMP_EVERY = 16
PTS_TAB = None


def pts_of(au):
    if PTS_TAB is not None and 0 <= au < len(PTS_TAB) and PTS_TAB[au] is not None:
        return int(PTS_TAB[au])
    return FIRST_PTS + TICKS_PER_FRAME * au


def be16(v):
    return struct.pack('>H', v)


def be32(v):
    return struct.pack('>I', v)


def rd16(b, o):
    return struct.unpack_from('>H', b, o)[0]


def pts_field(prefix, v):
    return bytes([prefix | ((v >> 29) & 0x0E) | 1,
                  (v >> 22) & 0xFF, ((v >> 14) & 0xFE) | 1,
                  (v >> 7) & 0xFF, ((v << 1) & 0xFE) | 1])


def scr_bytes(v27):
    base, ext = divmod(v27, 300)
    b = [0] * 6
    b[0] = 0x44 | ((base >> 27) & 0x38) | ((base >> 28) & 0x03)
    b[1] = (base >> 20) & 0xFF
    b[2] = ((base >> 12) & 0xF8) | 0x04 | ((base >> 13) & 0x03)
    b[3] = (base >> 5) & 0xFF
    b[4] = ((base << 3) & 0xF8) | 0x04 | ((ext >> 7) & 0x03)
    b[5] = ((ext << 1) & 0xFE) | 0x01
    return bytes(b)


def pack_header():
    return bytearray(b'\x00\x00\x01\xba' + b'\x00' * 6 + PACK_TAIL)


def padding_pes(n):
    """0xBE padding PES occupying exactly n bytes (n >= 6), payload 0xFF."""
    assert n >= 6, n
    return b'\x00\x00\x01\xbe' + be16(n - 6) + b'\xff' * (n - 6)


def pad_pack():
    p = pack_header()
    p += padding_pes(PACK - PHDR)
    assert len(p) == PACK
    return p


# ------------------------------------------------------------------ H.264 ES

def split_nals(es):
    starts, i = [], 0
    while True:
        j = es.find(b'\x00\x00\x01', i)
        if j < 0:
            break
        sc = 4 if j > 0 and es[j - 1] == 0 else 3
        starts.append((j - (sc - 3), j + 3))
        i = j + 3
    out = []
    for k, (st, body) in enumerate(starts):
        end = starts[k + 1][0] if k + 1 < len(starts) else len(es)
        out.append((st, es[body:end]))
    return out


def split_aus(es):
    """AUD-delimited access units -> list of (au_bytes, is_idr, offset, end)."""
    nals = split_nals(es)
    auds = [n for n in nals if (n[1][0] & 0x1F) == 9]
    if not auds or auds[0][0] != 0:
        sys.exit('ES does not start with an AUD')
    aus = []
    for k, (st, _) in enumerate(auds):
        en = auds[k + 1][0] if k + 1 < len(auds) else len(es)
        idr = any((nal[0] & 0x1F) == 5 for s, nal in nals if st <= s < en)
        aus.append((es[st:en], idr, st, en))
    return aus


def build_bf_payload(au_sizes, first_chunk):
    """0xBF payload.  The six u16 header fields hold the pack offsets (from the
    chunk's first pack, interleaved audio included) at which the 1st..4th AUs
    end, then 0,0 -- decoded from the JP reference.  They are patched with the
    final values after audio interleaving; zero placeholders are written here."""
    fields = (0, 0, 0, 0, 0, 0)
    n = len(au_sizes)
    out = bytearray(b'\x01\xe0')
    for v in fields:
        out += be16(v)
    out += be16(2 + 4 * n)
    out += be16(n)
    for i, sz in enumerate(au_sizes):
        # u16 size field + flag: JP stores size mod 65536 and sets flag bit0
        # as the 64 KiB carry bit (verified: JP AUs >65535 use 0x0081).
        if sz > 131071:
            sys.exit('AU too large for BF table: %d bytes' % sz)
        carry = 1 if sz > 65535 else 0
        flag = (0x0080 if i < n - 1 else 0x0000) | carry
        out += be16(flag) + be16(sz & 0xFFFF)
    return bytes(out)


# ------------------------------------------------------------------ JP audio

def parse_audio(jp):
    """Return [(pts, raw_pes_bytes)] for every 0xBD PES in the JP stream."""
    ps = jp[0x800:]
    out, pos = [], 0
    while pos < len(ps):
        if ps[pos:pos + 4] != b'\x00\x00\x01\xba':
            sys.exit('JP stream is not pack-aligned at %#x' % pos)
        ph = PHDR + (ps[pos + 13] & 0x07)
        i, pend = pos + ph, pos + PACK
        while i < pend:
            if ps[i:i + 4] == b'\x00\x00\x01\xbb':
                i += 6 + rd16(ps, i + 4)
                continue
            if ps[i:i + 3] != b'\x00\x00\x01':
                sys.exit('junk in JP pack %d at +%#x' % (pos // PACK, i - pos))
            sid = ps[i + 3]
            ln = rd16(ps, i + 4)
            total = 6 + ln
            if i + total > pend:
                sys.exit('PES overflow in JP pack %d' % (pos // PACK))
            if sid == 0xBD:
                flags = ps[i + 7]
                p = i + 9
                if flags & 0x80:
                    pts = ((ps[p] >> 1) & 0x07) << 30 | (ps[p + 1] << 22) | \
                          ((ps[p + 2] >> 1) << 15) | (ps[p + 3] << 7) | (ps[p + 4] >> 1)
                else:
                    pts = None
                out.append((pts, ps[i:i + total]))
            i += total
        pos += PACK
    # interpolate missing audio PTS (ATRAC3+ frame ~ 2048 samples @44.1k -> 4178 ticks)
    STEP = 4178
    n = len(out)
    idxs = [k for k in range(n) if out[k][0] is not None]
    if not idxs:
        for k in range(n):
            out[k] = (90000 + k * STEP, out[k][1])
    else:
        # leading
        first = idxs[0]
        for k in range(first - 1, -1, -1):
            out[k] = (out[first][0] - (first - k) * STEP, out[k][1])
        for a in range(len(idxs) - 1):
            i0, i1 = idxs[a], idxs[a + 1]
            p0, p1 = out[i0][0], out[i1][0]
            gap = i1 - i0
            for k in range(i0 + 1, i1):
                out[k] = (p0 + (p1 - p0) * (k - i0) // gap, out[k][1])
        last = idxs[-1]
        for k in range(last + 1, n):
            out[k] = (out[last][0] + (k - last) * STEP, out[k][1])
    return out


# ------------------------------------------------------------------ chunk build

def build_chunk(chunk, sizes, aus, is_first_chunk, first_extra):
    """Lay out one IDR GOP as video packs.

    Timestamp rule: a PES may carry PTS/DTS only when its payload starts
    exactly at an AU boundary, so the stamp belongs unambiguously to the first
    frame in that PES.  A due AU is reached by ending the previous payload
    exactly at that AU start; the 0xBE padding keeps the pack at 2048 bytes.
    If that would leave 1..5 bytes (too short for a 0xBE packet), they are
    absorbed as legal PES header stuffing instead.  Stamps are on the global
    90000+3003*i AU grid and therefore strictly increasing.

    Returns (packs, ref_pts, bad_leftover):
      packs        list of bytearray(2048) video packs
      ref_pts      PTS of the AU containing each pack's first payload byte
      bad_leftover always 0 (kept for compatibility with the caller)
    """
    chunk_es = b''.join(aus[i][0] for i in chunk)
    offs, acc = [], 0
    for s in sizes:
        offs.append(acc)
        acc += s
    bf = build_bf_payload(sizes, is_first_chunk)
    bf_total = 6 + len(bf)

    def au_at(p):
        for k, o in enumerate(offs):
            if o == p:
                return k
            if o > p:
                break
        return None

    def need_stamp(k):
        if PTS_TAB is not None:
            au = chunk[k]
            return (0 <= au < len(PTS_TAB)) and (PTS_TAB[au] is not None) and au > last_stamped
        return chunk[k] >= last_stamped + STAMP_EVERY

    def next_due(p):
        for k in range(len(offs)):
            if offs[k] > p and need_stamp(k):
                return offs[k]
        return None

    packs, refs = [], []
    end_local = [None] * min(4, len(chunk))
    pos, first = 0, True
    last_stamped = chunk[0] - STAMP_EVERY
    while pos < len(chunk_es):
        remain = len(chunk_es) - pos
        cur = chunk[max(0, next(k for k in range(len(offs) - 1, -1, -1)
                                if offs[k] <= pos))]
        refs.append(pts_of(cur))
        sys_len = len(SYS_HEADER) if first else 0
        extra = sys_len + (bf_total if first else 0)

        hlen = 0
        stamp = False
        k_at = au_at(pos)
        if PTS_TAB is not None:
            has_tab = (k_at is not None and 0 <= chunk[k_at] < len(PTS_TAB)
                       and PTS_TAB[chunk[k_at]] is not None)
            first_au = chunk[0]
            first_tab = (0 <= first_au < len(PTS_TAB) and PTS_TAB[first_au] is not None)
            if first:
                hlen = (13 + first_extra) if first_tab else first_extra
                assert k_at == 0
                stamp = first_tab
            elif has_tab and chunk[k_at] > last_stamped:
                hlen = 10
                stamp = True
        elif first:
            hlen = 13 + first_extra
            assert k_at == 0
            stamp = True
        elif k_at is not None and chunk[k_at] >= last_stamped + STAMP_EVERY:
            hlen = 10
            stamp = True

        cap = 2025 - hlen - extra
        payload = min(remain, cap)
        tgt = next_due(pos)
        if tgt is not None and tgt - pos <= cap:
            payload = tgt - pos
        leftover = cap - payload
        if 0 < leftover < 6:
            # A pack is 14 + extras + 9 + hlen + payload + pad; pad is either
            # 0 or a >=6-byte 0xBE packet.  Absorb 1..5 bytes as PES header
            # stuffing (MPEG-2 permits stuffing bytes in the PES header).
            hlen += leftover
            leftover = 0
        assert payload > 0

        kf = next((k for k, o in enumerate(offs) if pos <= o < pos + payload), None)
        if stamp:
            assert kf is not None and offs[kf] == pos, (pos, kf and offs[kf])
            ai = chunk[kf]
            pts = pts_of(ai)
            hdr = pts_field(0x30, pts) + pts_field(0x10, pts - TICKS_PER_FRAME)
            if first:
                hdr += PES_EXT_PSTD
            flags = 0xC1 if first else 0xC0
            hdr += b'\xff' * (hlen - len(hdr))
            last_stamped = ai
        else:
            flags = 0
            hdr = b'\xff' * hlen

        p = pack_header()
        if sys_len:
            p += SYS_HEADER
        if first:
            p += b'\x00\x00\x01\xbf' + be16(len(bf)) + bf
        p += b'\x00\x00\x01\xe0' + be16(3 + hlen + payload) + \
             bytes([0x81, flags, hlen]) + hdr + chunk_es[pos:pos + payload]
        if leftover:
            p += padding_pes(leftover)
        assert len(p) == PACK, (len(p), pos, hlen, payload, leftover)
        packs.append(p)
        pos += payload
        for j in range(len(end_local)):
            if end_local[j] is None and pos >= offs[j] + sizes[j]:
                end_local[j] = len(packs) - 1
        first = False
    return packs, refs, 0, end_local


# ------------------------------------------------------------------ mux

def mux(jp_path, es_path, out_path):
    jp = open(jp_path, 'rb').read()
    es = open(es_path, 'rb').read()
    if (len(jp) - 0x800) % PACK != 0 or len(jp) < 0x800 + PACK:
        sys.exit('unexpected JP size %d' % len(jp))
    target_stream = len(jp) - 0x800
    npacks_target = target_stream // PACK
    print('JP: %d bytes, %d packs; ES %d bytes' %
          (len(jp), npacks_target, len(es)))

    global PTS_TAB
    _pt = __import__('os').environ.get('PTS_TABLE', '') or ''
    if _pt:
        PTS_TAB = json.load(open(_pt))
        print('PTS_TABLE loaded:', len(PTS_TAB))
    audio = parse_audio(jp)
    print('audio: %d PES, pts %.3f..%.3f s, sizes %s' %
          (len(audio), audio[0][0] / 90000.0, audio[-1][0] / 90000.0,
           sorted(set(len(r) for _, r in audio))))
    if any(audio[i][0] > audio[i + 1][0] for i in range(len(audio) - 1)):
        sys.exit('audio PTS not monotonic')

    aus = split_aus(es)
    if len(aus) < 1:
        sys.exit('no AUs found')
    chunks = []
    import os as _os
    _cn = int(_os.environ.get('CHUNK_N', '0') or '0')
    _plan = _os.environ.get('CHUNK_PLAN', '') or ''
    if _plan:
        counts = json.load(open(_plan))['counts']
        idx = 0
        for c in counts:
            n = min(int(c), len(aus) - idx)
            if n <= 0:
                continue
            chunks.append(list(range(idx, idx + n)))
            idx += n
        if idx < len(aus):
            chunks[-1].extend(range(idx, len(aus)))
    else:
        for i, (_, idr, _, _) in enumerate(aus):
            if _cn > 0:
                if i % _cn == 0:
                    chunks.append([])
            else:
                if idr or not chunks:
                    chunks.append([])
            chunks[-1].append(i)
    print('AUs: %d, chunks: %d, AU sizes %d..%d' %
          (len(aus), len(chunks), min(len(a[0]) for a in aus),
           max(len(a[0]) for a in aus)))
    print('chunk lengths min/max: %d/%d' %
          (min(len(c) for c in chunks), max(len(c) for c in chunks)))

    video_packs, video_refs = [], []
    chunk_video_start, chunk_end_local = [], []
    n_retry = 0
    for ci, chunk in enumerate(chunks):
        sizes = [len(aus[i][0]) for i in chunk]
        extra = 0
        for _ in range(8):
            pk, rf, bad, el = build_chunk(chunk, sizes, aus, ci == 0, extra)
            if not bad:
                break
            extra += bad
            n_retry += 1
        else:
            sys.exit('cannot lay out chunk %d' % ci)
        chunk_video_start.append(len(video_packs))
        chunk_end_local.append(el)
        video_packs.extend(pk)
        video_refs.extend(rf)
    print('video/pack layout: %d packs (%d chunks, %d retries)' %
          (len(video_packs), len(chunks), n_retry))

    # ---- JP pack alignment: chunk starts at the same pack indices as JP
    jp_starts = None
    if _os.environ.get('JP_ALIGN', '') == '1':
        jp_starts = []
        n_jp = (len(jp) - 0x800) // PACK
        for i in range(n_jp):
            p = jp[0x800 + i * PACK:0x800 + (i + 1) * PACK]
            if p.find(b'\x00\x00\x01\xbf', 14) >= 0:
                jp_starts.append(i)
        print('JP_ALIGN: %d chunk starts' % len(jp_starts))

    # ---- interleave audio packs by PTS
    audio_i, n_audio_packs = 0, 0
    stream = []
    abs_of_video = []

    def emit_audio():
        nonlocal audio_i, n_audio_packs
        pts, raw = audio[audio_i]
        p = pack_header()
        p += raw
        left = PACK - len(p)
        if left >= 6:
            p += padding_pes(left)
        elif left:
            sys.exit('audio pack leftover %d too small for BE' % left)
        assert len(p) == PACK
        stream.append(p)
        audio_i += 1
        n_audio_packs += 1

    chunk_first = {}
    for ci, vs in enumerate(chunk_video_start):
        chunk_first.setdefault(vs, ci)
    for idx, p in enumerate(video_packs):
        if idx:
            while audio_i < len(audio) and audio[audio_i][0] <= video_refs[idx]:
                emit_audio()
        if jp_starts is not None and idx in chunk_first:
            ci = chunk_first[idx]
            if ci < len(jp_starts):
                target = jp_starts[ci]
                remaining_v = len(video_packs) - idx
                if target + remaining_v > npacks_target:
                    target = len(stream)
                while len(stream) < target:
                    pp = pack_header()
                    left = PACK - len(pp)
                    pp += padding_pes(left)
                    assert len(pp) == PACK
                    stream.append(pp)
        abs_of_video.append(len(stream))
        stream.append(p)
    while audio_i < len(audio):
        emit_audio()
    print('audio packs: %d' % n_audio_packs)

    # ---- patch the BF header fields: pack offsets of the first 4 AU ends
    # (relative to the chunk's first pack, interleaved audio packs included).
    # Entries for absent AUs are 0xFFFF (as in JP chunk 17, n=2).
    for ci, el in enumerate(chunk_end_local):
        start_abs = abs_of_video[chunk_video_start[ci]]
        start_pack = stream[start_abs]
        off = PHDR + len(SYS_HEADER)
        assert start_pack[off:off + 4] == b'\x00\x00\x01\xbf', (ci, off)
        bf = off + 6
        assert start_pack[bf:bf + 2] == b'\x01\xe0'
        vals = []
        for j in range(4):
            if j < len(el) and el[j] is not None:
                vals.append(abs_of_video[chunk_video_start[ci] + el[j]] - start_abs)
            else:
                vals.append(0xFFFF)
        struct.pack_into('>6H', start_pack, bf + 2, *(vals + [0, 0]))

    # ---- trailing padding packs
    if len(stream) > npacks_target:
        sys.exit('content needs %d packs > target %d' % (len(stream), npacks_target))
    n_pad = npacks_target - len(stream)
    stream.extend(pad_pack() for _ in range(n_pad))

    # ---- SCR ramp (real-time average across the stream)
    last_ts = FIRST_PTS + TICKS_PER_FRAME * len(aus)
    pace = ((last_ts * 300) - SCR0) // len(stream)
    for i, p in enumerate(stream):
        p[4:10] = scr_bytes(SCR0 + i * pace)
        assert len(p) == PACK

    # ---- header: reuse JP 0x800 header verbatim, stream size updated
    hdr = bytearray(jp[:0x800])
    hdr[0x08:0x0C] = be32(0x800)
    stream_len = len(stream) * PACK
    hdr[0x0C:0x10] = be32(stream_len)
    assert stream_len == target_stream, (stream_len, target_stream)
    with open(out_path, 'wb') as f:
        f.write(bytes(hdr))
        for p in stream:
            f.write(bytes(p))

    print('packs: %d total = %d content(%d video) + %d padding' %
          (len(stream), len(stream) - n_pad, len(video_packs), n_pad))
    print('wrote %s (%d bytes)' % (out_path, 0x800 + stream_len))
    return len(stream)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--jp', default=JP)
    ap.add_argument('--es', default=ES)
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args()
    mux(a.jp, a.es, a.out)
