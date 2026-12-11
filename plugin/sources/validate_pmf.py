# -*- coding: utf-8 -*-
"""
Strict validator for the rebuilt PSMF.

Checks:
  1. pack structure: every 0x000001BA at a 2048-aligned stream offset, every
     pack exactly 2048 bytes = 14-byte pack header + system header (pack 0)
     + 0xBF index (chunk starts) + one video PES (+ 0xBE padding) or one audio
     PES (+ padding) or a padding pack.
  2. video PES payload = 2025 - PES_header_len - extras (system header / BF /
     trailing BE) so every pack is exactly 2048.
  3. 0xBF AU-size index vs. the demuxed ES: n, table length, flags, exact
     AU byte sizes (u16 + JP 64 KiB carry bit in flag bit 0).
  4. PTS/DTS: 90000+3003*i grid, DTS=PTS-3003, stamps on every chunk start
     (flags 0xC1 + 1E6050) and every >=16 frames (flags 0xC0), max stamp gap
     < 0.7 s, stamp belongs to first AU starting inside that PES payload.
  5. video ES byte-identical to the input ES; audio PES byte-identical to the
     JP reference packets; header fields match JP.
  6. ffmpeg full decode: no errors; ffprobe frame count = the ES AU count.
"""
import argparse
import os
import struct
import subprocess
import sys

WORK = r'D:\ds工作区\p2umd\work'
JP = os.path.join(WORK, 'jp_movies', 'F0141.pmf')
ES = os.path.join(WORK, 'cavlc', 'final', 'F0141.h264')
OUT = os.path.join(WORK, 'cavlc', 'final', 'F0141.pmf')
FFMPEG = r'C:\ffmpeg\bin\ffmpeg.exe'
FFPROBE = r'C:\ffmpeg\bin\ffprobe.exe'

PACK = 2048
PHDR = 14
SYS_HEADER = bytes.fromhex('000001bb000c80c35180f07fb9e050bde008')
EXPECTED_SIZE = None  # derived from the JP reference size
FIRST_PTS = 90000
TICKS = 3003
STAMP_EVERY = 16

fails = []


def check(cond, msg):
    print(('  PASS  ' if cond else '  FAIL  ') + msg)
    if not cond:
        fails.append(msg)
    return cond


def rd16(b, o):
    return struct.unpack_from('>H', b, o)[0]


def pts_decode(b, o):
    return ((b[o] >> 1) & 0x07) << 30 | b[o + 1] << 22 | \
           ((b[o + 2] >> 1) << 15) | b[o + 3] << 7 | b[o + 4] >> 1


def scr_decode(b, o):
    base = ((b[o] & 0x38) >> 3 << 30) | ((b[o] & 0x03) << 28) | (b[o + 1] << 20) | \
           ((b[o + 2] & 0xF8) >> 3 << 15) | ((b[o + 2] & 0x03) << 13) | \
           (b[o + 3] << 5) | (b[o + 4] >> 3)
    ext = ((b[o + 4] & 0x03) << 7) | (b[o + 5] >> 1)
    return base * 300 + ext


def aud_offsets(es):
    nals, i = [], 0
    while True:
        j = es.find(b'\x00\x00\x01', i)
        if j < 0:
            break
        sc = 4 if j > 0 and es[j - 1] == 0 else 3
        nals.append((j - (sc - 3), j + 3, es[j + 3] & 0x1F))
        i = j + 3
    return [st for st, body, t in nals if t == 9]


def split_aus(es):
    auds = aud_offsets(es)
    return [(auds[k], auds[k + 1] if k + 1 < len(auds) else len(es))
            for k in range(len(auds))]


def main():
    global JP, ES, OUT, EXPECTED_SIZE
    ap = argparse.ArgumentParser(
        description='Strict structure validator for a rebuilt PMF. '
                    'Defaults to F0141; paths are derived from OUT when possible.')
    ap.add_argument('out_pos', nargs='?', default=None,
                    help='output PMF (or use --out)')
    ap.add_argument('jp_pos', nargs='?', default=None,
                    help='JP reference PMF (or use --jp)')
    ap.add_argument('es_pos', nargs='?', default=None,
                    help='source .h264 ES (or use --es; default OUT with .h264)')
    ap.add_argument('--out', dest='out_opt', default=None)
    ap.add_argument('--jp', dest='jp_opt', default=None)
    ap.add_argument('--es', dest='es_opt', default=None)
    args = ap.parse_args()
    out = args.out_opt or args.out_pos or OUT
    jp_path = args.jp_opt or args.jp_pos or os.path.join(
        WORK, 'jp_movies', os.path.basename(out))
    es_path = args.es_opt or args.es_pos or (os.path.splitext(out)[0] + '.h264')
    JP, ES, OUT = jp_path, es_path, out
    EXPECTED_SIZE = os.path.getsize(JP)

    jp = open(JP, 'rb').read()
    es = open(ES, 'rb').read()
    data = open(OUT, 'rb').read()
    print('== files ==')
    print('  output %s: %d bytes' % (OUT, len(data)))
    print('  ES: %d bytes, JP: %d bytes' % (len(es), len(jp)))

    aus_all = split_aus(es)
    num_aus = len(aus_all)

    def _is_idr(st, en):
        i = st
        while True:
            j = es.find(b'\x00\x00\x01', i, en)
            if j < 0:
                return False
            if (es[j + 3] & 0x1F) == 5:
                return True
            i = j + 3

    num_chunks = 0
    for st, en in aus_all:
        if _is_idr(st, en) or num_chunks == 0:
            num_chunks += 1

    n_jp_audio = 0
    psj = jp[0x800:]
    posj = 0
    while posj < len(psj):
        phj = PHDR + (psj[posj + 13] & 7)
        ij, pendj = posj + phj, posj + PACK
        while ij < pendj:
            if psj[ij:ij + 4] == b'\x00\x00\x01\xbb':
                ij += 6 + rd16(psj, ij + 4)
                continue
            if psj[ij + 3] == 0xBD:
                n_jp_audio += 1
            ij += 6 + rd16(psj, ij + 4)
        posj += PACK
    print('  ES structure: %d AUs, %d IDR chunks; JP audio PES: %d' %
          (num_aus, num_chunks, n_jp_audio))

    # ---------------------------------------------------------------- size / header
    print('\n== header / size ==')
    check(len(data) == EXPECTED_SIZE,
          'output size %d == %d' % (len(data), EXPECTED_SIZE))
    check(data[:8] == b'PSMF0015', 'magic PSMF0015')
    check(struct.unpack_from('>I', data, 8)[0] == 0x800, 'header size 0x800')
    stream_len = struct.unpack_from('>I', data, 12)[0]
    check(stream_len == len(data) - 0x800,
          'header stream length %d == file-0x800 (%d)' % (stream_len, len(data) - 0x800))
    check((len(data) - 0x800) % PACK == 0, 'stream is a whole number of 2048-byte packs')
    check(data[:0x0C] == jp[:0x0C] and data[0x10:0x800] == jp[0x10:0x800],
          '0x800 header identical to JP reference (except stream length field)')
    first = int.from_bytes(data[0x54:0x5A], 'big')
    last = int.from_bytes(data[0x5A:0x60], 'big')
    check(first == FIRST_PTS, 'header firstTS = %d' % first)
    jp_last = int.from_bytes(jp[0x5A:0x60], 'big')
    grid_last = FIRST_PTS + TICKS * num_aus
    note = '' if jp_last == grid_last else \
        ' (frame grid would end at %d; JP header itself differs)' % grid_last
    check(last == jp_last, 'header lastTS = %d (JP reference)%s' % (last, note))
    check(rd16(data, 0x80) == 2, 'header numStreams = 2')
    print('        0x82 video entry: %s' % data[0x82:0x92].hex())
    print('        0x92 audio entry: %s' % data[0x92:0xA2].hex())

    ps = data[0x800:]
    npacks = len(ps) // PACK

    # ---------------------------------------------------------------- 0xBA alignment
    print('\n== pack alignment ==')
    offs = []
    k = ps.find(b'\x00\x00\x01\xba')
    while k >= 0:
        offs.append(k)
        k = ps.find(b'\x00\x00\x01\xba', k + 4)
    bad_ba = [o for o in offs if o % PACK]
    check(len(offs) - len(bad_ba) == npacks,
          'pack headers: %d of %d 0x000001BA hits are at 2048-aligned offsets' %
          (len(offs) - len(bad_ba), len(offs)))
    # Non-aligned 0x000001BA hits can legitimately occur in (a) the 0xBF AU-size
    # table when an entry happens to be 00 00 01 BA (flag 0, size 0x1BA) or
    # (b) the ATRAC3+ payload bytes copied verbatim from JP.  They are classified
    # after the pack walk below.

    # ---------------------------------------------------------------- pack walk
    print('\n== pack walk / PES structure ==')
    packs = []
    errors = []
    for idx in range(npacks):
        pos = idx * PACK
        pack = ps[pos:pos + PACK]
        rec = dict(idx=idx, scr=None, sids=[], sys=None, bf=None, video=None,
                   audio=[], padding=[], pes=[], raw=pack)
        if pack[:4] != b'\x00\x00\x01\xba':
            errors.append('pack %d: no pack start code' % idx)
            continue
        ph = PHDR + (pack[13] & 0x07)
        if ph != PHDR:
            errors.append('pack %d: pack header stuffing %d' % (idx, ph - PHDR))
        rec['scr'] = scr_decode(pack, 4)
        i = ph
        while i < PACK:
            if pack[i:i + 4] == b'\x00\x00\x01\xbb':
                ln = rd16(pack, i + 4)
                rec['sys'] = pack[i:i + 6 + ln]
                i += 6 + ln
                continue
            if pack[i:i + 3] != b'\x00\x00\x01':
                errors.append('pack %d: junk at +%#x: %s' % (idx, i, pack[i:i + 8].hex()))
                break
            sid = pack[i + 3]
            ln = rd16(pack, i + 4)
            total = 6 + ln
            if i + total > PACK:
                errors.append('pack %d: PES %#x overflows pack' % (idx, sid))
                break
            p = dict(sid=sid, off=i, len=ln, total=total, pts=None, dts=None,
                     flags=0, opts=0, payload_len=0, payload=b'', raw=pack[i:i + total])
            if sid in (0xE0, 0xBD):
                b6, flags, opts = pack[i + 6], pack[i + 7], pack[i + 8]
                p['flags'] = flags
                p['opts'] = opts
                if b6 != 0x81:
                    errors.append('pack %d PES %#x: byte6 %#x != 0x81' % (idx, sid, b6))
                if flags & 0x80:
                    p['pts'] = pts_decode(pack, i + 9)
                if flags & 0x40:
                    p['dts'] = pts_decode(pack, i + 14)
                p['payload_len'] = ln - 3 - opts
                p['payload'] = pack[i + 9 + opts:i + 6 + ln]
            rec['pes'].append(p)
            rec['sids'].append(sid)
            if sid == 0xE0:
                rec['video'] = p
            elif sid == 0xBF:
                rec['bf'] = p
            elif sid == 0xBD:
                rec['audio'].append(p)
            elif sid == 0xBE:
                rec['padding'].append(p)
            i += total
        used = ph + (len(rec['sys']) if rec['sys'] else 0) + sum(p['total'] for p in rec['pes'])
        if used != PACK:
            errors.append('pack %d: components sum to %d != 2048' % (idx, used))
        packs.append(rec)

    check(not errors, 'pack walk: %d packs parsed, 0 errors (got %d)' %
          (len(packs), len(errors)))
    for e in errors[:20]:
        print('        ' + e)

    def pes_at(o):
        pi, loc = divmod(o, PACK)
        if pi >= len(packs):
            return None
        for x in packs[pi]['pes']:
            if x['off'] <= loc < x['off'] + x['total']:
                return x['sid']
        return None

    classified = [pes_at(o) for o in bad_ba]
    kinds = {}
    for sid in classified:
        kinds[sid] = kinds.get(sid, 0) + 1
    check(all(sid is not None for sid in classified),
          'non-aligned 0x000001BA hits lie inside parsed PES bodies, not pack '
          'headers (%d hits: %s)' %
          (len(bad_ba), ', '.join('%d x 0x%02X' % (v, k) for k, v in kinds.items())
           if kinds else 'none'))

    # ---------------------------------------------------------------- pack taxonomy
    print('\n== pack taxonomy ==')
    video = [(r['idx'], r['video']) for r in packs if r['video']]
    bf_packs = [r for r in packs if r['bf']]
    audio_pes = [(r['idx'], a) for r in packs for a in r['audio']]
    pad_packs = [r for r in packs if r['padding'] and not (r['video'] or r['audio'])]
    min_pes = (len(es) + 2024) // 2025
    max_pes = num_aus + (len(es) + 2014) // 2015
    check(min_pes <= len(video) <= max_pes,
          'video PES count: %d (%d..%d expected for %d AUs)' %
          (len(video), min_pes, max_pes, num_aus))
    check(len(video) + len(audio_pes) + len(pad_packs) == npacks,
          'every pack is video, audio, or padding: %d + %d + %d = %d' %
          (len(video), len(audio_pes), len(pad_packs), npacks))
    check(len(audio_pes) == n_jp_audio,
          'audio PES count: %d (JP %d)' % (len(audio_pes), n_jp_audio))
    check(len(bf_packs) == num_chunks,
          'BF index packet count: %d (%d chunks)' % (len(bf_packs), num_chunks))
    print('        packs: %d = video %d + audio %d + padding %d;  BF %d, BE %d' %
          (len(packs), len(video), len(audio_pes), len(pad_packs), len(bf_packs),
           sum(len(r['padding']) for r in packs)))

    bad_pattern = []
    for r in packs:
        sids = r['sids']
        core = [s for s in sids if s != 0xBE]
        if r['video']:
            want = [0xBF, 0xE0] if r['bf'] else [0xE0]
            if core != want:
                bad_pattern.append((r['idx'], 'video pack PES seq %s' % core))
        elif r['audio']:
            if core != [0xBD]:
                bad_pattern.append((r['idx'], 'audio pack PES seq %s' % core))
        else:
            if core:
                bad_pattern.append((r['idx'], 'neither video nor audio: %s' % core))
            elif not r['padding']:
                bad_pattern.append((r['idx'], 'empty pack'))
        if r['sys'] is not None and r['idx'] != 0:
            bad_pattern.append((r['idx'], 'system header outside pack 0'))
        if r['bf'] and not r['video']:
            bad_pattern.append((r['idx'], 'BF without video'))
        if r['video'] and r['sys'] is None and r['idx'] == 0:
            bad_pattern.append((0, 'missing system header'))
    check(not bad_pattern, 'pack component patterns (%d violations)' % len(bad_pattern))
    for b in bad_pattern[:10]:
        print('        ', b)

    check(packs[0]['sys'] == SYS_HEADER, 'pack 0 system header == Sony 18-byte constant')
    check(packs[0]['bf'] is not None and packs[0]['video'] is not None,
          'pack 0 = system header + BF index + video PES')
    check(all(r['sys'] is None for r in packs[1:]),
          'system header appears only in pack 0')

    scrs = [r['scr'] for r in packs]
    check(all(scrs[i] < scrs[i + 1] for i in range(len(scrs) - 1)),
          'SCR strictly increasing (%d..%d)' % (scrs[0], scrs[-1]))

    # ---------------------------------------------------------------- video payload rule
    print('\n== video PES payload accounting ==')
    n_full = n_stamp = n_ext = n_be = n_other = n_stuffed = n_stuff0 = 0
    n_chunk = sum(1 for r in packs if r['bf'])
    payload_bad = []
    for r in packs:
        v = r['video']
        if not v:
            continue
        extras = (len(r['sys']) if r['sys'] else 0) + \
                 (r['bf']['total'] if r['bf'] else 0) + \
                 sum(x['total'] for x in r['padding'])
        want = 2025 - v['opts'] - extras
        if v['payload_len'] != want:
            payload_bad.append((r['idx'], v['payload_len'], want, extras))
        if v['flags'] == 0xC1:
            n_ext += 1
            if v['opts'] != 13:
                n_stuffed += 1
        elif v['flags'] == 0xC0:
            n_stamp += 1
            if v['opts'] != 10:
                n_stuffed += 1
        elif v['flags'] == 0:
            if 0 < v['opts'] <= 5:
                n_stuff0 += 1
            elif v['opts'] != 0:
                n_other += 1
            elif r['padding']:
                n_be += 1
            else:
                n_full += 1
        else:
            n_other += 1
    check(not payload_bad,
          'video payload = 2025 - opts - extras for all %d video PES (%d violations)' %
          (len(video), len(payload_bad)))
    for b in payload_bad[:10]:
        print('        ', b)
    check(n_other == 0, 'PES flags/header lengths are 0/(0 or 1..5 stuffing), '
                        '0xC0/>=10, 0xC1/>=13 (violations: %d)' % n_other)
    print('        layout: plain(2025)=%d, PTS(2015)=%d, PTS+ext(2012)=%d; '
          'chunk-start packs with sys/BF=%d; video packs closed by 0xBE=%d; '
          'header-stuffed=%d (+%d plain-PES stuffing packs)' %
          (n_full, n_stamp, n_ext, n_chunk,
           sum(1 for r in packs if r['video'] and r['padding']), n_stuffed, n_stuff0))
    check(n_ext == num_chunks, 'chunk-start PES (0xC1) = %d' % num_chunks)
    check(n_chunk == num_chunks,
          'all chunk-start packs contain the 0xBF index and a 0xC1 video PES')

    # ---------------------------------------------------------------- reassemble ES
    print('\n== video ES / AU ==')
    ves = bytearray()
    for r in packs:
        if r['video']:
            ves += r['video']['payload']
    check(bytes(ves) == es,
          'demuxed video ES byte-identical to input ES (%d bytes)' % len(ves))
    aus = split_aus(bytes(ves))
    au_sizes = [en - st for st, en in aus]
    check(len(aus) == num_aus, 'AUs = %d (ES has %d)' % (len(aus), num_aus))
    check(sum(au_sizes) == len(es), 'AU sizes sum to ES length')
    # IDR flags
    idr = []
    for st, en in aus:
        found = False
        i = st
        while True:
            j = ves.find(b'\x00\x00\x01', i, en)
            if j < 0:
                break
            if (ves[j + 3] & 0x1F) == 5:
                found = True
                break
            i = j + 3
        idr.append(found)
    check(sum(idr) == num_chunks, 'IDR AUs = %d (%d chunks)' % (sum(idr), num_chunks))

    # video PES -> ES ranges + pack indices (needed for BF field checks)
    es_cursor = 0
    pes_ranges = []
    for r in packs:
        if r['video']:
            pes_ranges.append((es_cursor, es_cursor + r['video']['payload_len'], r))
            es_cursor += r['video']['payload_len']
    check(es_cursor == len(ves), 'video PES payloads cover the whole ES')

    # ---------------------------------------------------------------- BF tables
    print('\n== 0xBF AU-size index tables ==')
    bf_ok = True
    bf_n_total = 0
    bf_sizes_ok = True
    bf_fields_ok = True
    au_k = 0
    for r in packs:
        if not r['bf']:
            continue
        chunk_no = len([1 for x in packs if x['bf'] and x['idx'] < r['idx']])
        p = r['bf']['raw'][6:]
        ok = len(p) >= 18 and p[:2] == b'\x01\xe0'
        fields = struct.unpack_from('>6H', p, 2) if len(p) >= 14 else ()
        tablen, n = struct.unpack_from('>2H', p, 14) if len(p) >= 18 else (0, 0)
        sizes, flags = [], []
        for j in range(n):
            flag, sz = struct.unpack_from('>2H', p, 18 + 4 * j)
            flags.append(flag)
            sizes.append(sz + (65536 if flag & 1 else 0))
        real = au_sizes[au_k:au_k + n]
        if sizes != real:
            bf_sizes_ok = False
            ok = False
        # expected header fields: pack offset (from chunk start) of the end of
        # the 1st..4th AU, 0xFFFF when the chunk has fewer AUs, then 0,0.
        exp_fields = []
        for j in range(4):
            if j < n:
                en = aus[au_k + j][1]
                hit = next((q for q in pes_ranges if q[0] < en <= q[1]), None)
                exp_fields.append(hit[2]['idx'] - r['idx'] if hit else -1)
            else:
                exp_fields.append(0xFFFF)
        exp_fields += [0, 0]
        if fields != tuple(exp_fields):
            bf_fields_ok = False
            ok = False
        ok = ok and n > 0 and au_k + n <= len(aus) and idr[au_k]
        ok = ok and flags[-1] in (0x0000, 0x0001) and all(f in (0x0080, 0x0081) for f in flags[:-1])
        ok = ok and len(p) == 18 + 4 * n
        ok = ok and tablen == 2 + 4 * n
        if not ok:
            bf_ok = False
            print('        BF #%d pack %d FAIL: n=%d tablen=%d sizes_match=%s '
                  'fields=%s exp=%s len=%d' %
                  (chunk_no, r['idx'], n, tablen, sizes == real, fields,
                   tuple(exp_fields), len(p)))
        bf_n_total += n
        au_k += n
    check(bf_ok and au_k == len(aus),
          'all BF tables: n/tablen/fields/flags/sizes match real AUs (cover %d/%d)' %
          (au_k, len(aus)))
    check(bf_n_total == num_aus, 'BF n sum = %d (AUs %d)' % (bf_n_total, num_aus))
    check(bf_sizes_ok, 'every BF auSize matches the real AU byte size (u16+carry)')
    check(bf_fields_ok,
          'BF header fields = pack offset of 1st..4th AU end (0xFFFF if absent), 0,0')
    check(all(r['video'] and r['video']['flags'] == 0xC1 for r in packs if r['bf']),
          'every BF pack carries a chunk-start PES (flags 0xC1)')
    check(sum(1 for r in packs if r['video'] and r['video']['flags'] == 0xC1) == len(bf_packs),
          '0xC1 chunk-start PES count == BF count')

    # ---------------------------------------------------------------- stamps
    print('\n== PTS/DTS stamping ==')
    stamp_ok = True
    chunk_starts = [r for r in packs if r['video'] and r['video']['flags'] == 0xC1]
    chunk_aus = []
    k = 0
    for r in packs:
        if r['bf']:
            p = r['bf']['raw'][6:]
            n = struct.unpack_from('>H', p, 16)[0]
            chunk_aus.append((k, n))
            k += n
    check(len(chunk_aus) == len(chunk_starts),
          'chunk AU ranges (%d) match chunk-start PES (%d)' % (len(chunk_aus), len(chunk_starts)))

    au_off = [st for st, en in aus]
    es_cursor = 0
    pes_ranges = []
    for r in packs:
        if r['video']:
            pes_ranges.append((es_cursor, es_cursor + r['video']['payload_len'], r))
            es_cursor += r['video']['payload_len']

    last_stamp_au = None
    prev_pts = None
    max_gap = 0
    n_c0 = 0
    bf_pack_index = {r['idx']: i for i, r in enumerate([x for x in packs if x['bf']])}
    for st, en, r in pes_ranges:
        ai = next((i for i, o in enumerate(au_off) if st <= o < en), None)
        v = r['video']
        if v['flags'] == 0xC1:
            cno = bf_pack_index[r['idx']]
            a0 = chunk_aus[cno][0]
            exp = FIRST_PTS + TICKS * a0
            if v['pts'] != exp or v['dts'] != exp - TICKS or v['opts'] < 13:
                stamp_ok = False
                print('        pack %d chunk %d: bad stamp pts=%s exp=%d dts=%s opts=%d' %
                      (r['idx'], cno, v['pts'], exp, v['dts'], v['opts']))
            if ai != a0:
                stamp_ok = False
                print('        pack %d chunk %d: first AU in payload %s != %d' %
                      (r['idx'], cno, ai, a0))
            if prev_pts is not None:
                max_gap = max(max_gap, v['pts'] - prev_pts)
            last_stamp_au = a0
            prev_pts = v['pts']
        elif v['flags'] == 0xC0:
            n_c0 += 1
            exp = FIRST_PTS + TICKS * ai if ai is not None else None
            if ai is None or v['pts'] != exp or v['dts'] != exp - TICKS or v['opts'] < 10:
                stamp_ok = False
                print('        pack %d: bad PTS stamp pts=%s ai=%s opts=%d' %
                      (r['idx'], v['pts'], ai, v['opts']))
            if last_stamp_au is not None and ai is not None and ai < last_stamp_au + STAMP_EVERY:
                stamp_ok = False
                print('        pack %d: stamp %d < last(%d)+16' % (r['idx'], ai, last_stamp_au))
            if prev_pts is not None and v['pts'] is not None:
                max_gap = max(max_gap, v['pts'] - prev_pts)
            last_stamp_au = ai
            prev_pts = v['pts']
        else:
            if v['flags'] != 0:
                stamp_ok = False
                print('        pack %d: unknown flags %#x' % (r['idx'], v['flags']))
            if last_stamp_au is not None and ai is not None and ai >= last_stamp_au + STAMP_EVERY:
                stamp_ok = False
                print('        pack %d: missed stamp at AU %d (last %d)' % (r['idx'], ai, last_stamp_au))
    check(stamp_ok, 'all stamps on the 90000+3003*i grid, DTS=PTS-3003, '
                    'first AU of payload, >=16 frames apart (%d x 0xC1, %d x 0xC0)' %
          (len(chunk_starts), n_c0))
    check(max_gap < 63000, 'max stamped PTS gap %d ticks = %.3f s < 0.7 s' %
          (max_gap, max_gap / 90000.0))
    check(n_c0 + len(chunk_starts) > 0, 'stamps present')

    # ---------------------------------------------------------------- audio identity
    print('\n== audio ==')
    def jp_audio():
        psj = jp[0x800:]
        out, pos = [], 0
        while pos < len(psj):
            ph = PHDR + (psj[pos + 13] & 7)
            i, pend = pos + ph, pos + PACK
            while i < pend:
                if psj[i:i + 4] == b'\x00\x00\x01\xbb':
                    i += 6 + rd16(psj, i + 4)
                    continue
                sid = psj[i + 3]
                ln = rd16(psj, i + 4)
                if sid == 0xBD:
                    out.append(psj[i:i + 6 + ln])
                i += 6 + ln
            pos += PACK
        return out

    ref_audio = jp_audio()
    got_audio = [a['raw'] for _, a in audio_pes]
    check(len(got_audio) == len(ref_audio) and all(a == b for a, b in zip(got_audio, ref_audio)),
          'all %d audio PES byte-identical to JP reference' % len(got_audio))
    apts = [a['pts'] for _, a in audio_pes]
    # Some JP references omit the PTS on individual ATRAC3+ PES packets; the
    # muxer interpolates them (4178 ticks per frame) only for interleaving and
    # copies the packets byte-identically, so the output inherits the gaps.
    missing = sum(1 for p in apts if p is None)
    STEP = 4178
    n_ap = len(apts)
    idxs = [i for i, v in enumerate(apts) if v is not None]
    if idxs:
        for i in range(idxs[0] - 1, -1, -1):
            apts[i] = apts[idxs[0]] - (idxs[0] - i) * STEP
        for a0, a1 in zip(idxs, idxs[1:]):
            p0, p1 = apts[a0], apts[a1]
            gap = a1 - a0
            for k in range(a0 + 1, a1):
                apts[k] = p0 + (p1 - p0) * (k - a0) // gap
        for i in range(idxs[-1] + 1, n_ap):
            apts[i] = apts[idxs[-1]] + (i - idxs[-1]) * STEP
    else:
        apts = [90000 + i * STEP for i in range(n_ap)]
    if missing:
        print('        note: %d of %d JP audio PES carry no PTS; interpolated at '
              '4178 ticks/frame (packets are copied byte-identically)' % (missing, n_ap))
    check(all(apts[i] < apts[i + 1] for i in range(len(apts) - 1)),
          'audio PES ordered by increasing PTS (%.3f..%.3f s)' %
          (apts[0] / 90000.0, apts[-1] / 90000.0))
    check(all(14 + a['total'] + sum(x['total'] for x in r['padding']) == 2048
              for r in packs for a in r['audio']),
          'every audio pack = 14 + 0xBD PES + 0xBE padding = 2048')
    pad_ok = True
    for r in pad_packs:
        b = r['padding'][0]
        if b['len'] != 2028 or b['raw'][6:] != b'\xff' * 2028:
            pad_ok = False
    check(pad_ok, 'trailing padding packs: one 0xBE PES, len 2028, 2028 x 0xFF (%d packs)' %
          len(pad_packs))

    # ---------------------------------------------------------------- ffmpeg
    print('\n== ffmpeg decode ==')
    cmd = [FFMPEG, '-hide_banner', '-v', 'error', '-i', OUT, '-f', 'null', '-']
    r = subprocess.run(cmd, capture_output=True, text=True)
    print('  $ ' + ' '.join(cmd))
    print('  exit code: %d' % r.returncode)
    out = (r.stdout + r.stderr).strip()
    print('  decoder output: %s' % (out if out else '(none)'))
    check(r.returncode == 0 and not out, 'ffmpeg full decode without errors')

    print('\n== ffprobe frame count ==')
    cmd = [FFPROBE, '-v', 'error', '-select_streams', 'v:0', '-count_frames',
           '-show_entries', 'stream=nb_read_frames,codec_name,width,height',
           '-of', 'default=nw=1', OUT]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print('  $ ' + ' '.join(cmd))
    print('  exit code: %d' % r.returncode)
    print('  ' + r.stdout.strip().replace('\n', '\n  '))
    frames = None
    for line in r.stdout.splitlines():
        if line.startswith('nb_read_frames='):
            frames = int(line.split('=', 1)[1])
    check(r.returncode == 0 and frames == num_aus,
          'decoded video frames = %s (expect %d)' % (frames, num_aus))

    cmd = [FFPROBE, '-v', 'error', '-select_streams', 'a:0',
           '-show_entries', 'stream=codec_name,sample_rate,channels',
           '-of', 'default=nw=1', OUT]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.stdout.strip():
        print('  audio: ' + r.stdout.strip().replace('\n', ', '))
    else:
        print('  audio: not exposed by ffmpeg (0xBD private stream; JP reference '
              'behaves the same) - audio is verified byte-identically above')

    print('\n== summary ==')
    print('  output size: %d bytes (%.3f MB)' % (len(data), len(data) / 1048576))
    print('  packs: %d; video PES: %d; BF chunks: %d; audio PES: %d; padding packs: %d' %
          (len(packs), len(video), len(bf_packs), len(audio_pes), len(pad_packs)))
    if fails:
        print('\nRESULT: FAIL (%d checks failed)' % len(fails))
        for f in fails:
            print('  - ' + f)
        return 1
    print('\nRESULT: ALL CHECKS PASSED')
    return 0


if __name__ == '__main__':
    sys.exit(main())
