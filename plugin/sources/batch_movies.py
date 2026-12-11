# -*- coding: utf-8 -*-
"""Batch pipeline v2: per-movie bitrate budget from JP reference, with retries."""
import os
import re
import struct
import subprocess
import sys

WORK = r'D:\ds工作区\p2umd\work'
ISO = os.path.join(WORK, 'P2IS_JP.ISO')
CN_DIR = os.path.join(WORK, 'cn_movies')
OUT_DIR = os.path.join(WORK, 'cavlc', 'final')
JP_DIR = os.path.join(WORK, 'jp_movies')
MUX = os.path.join(WORK, 'muxer', 'mux_pmf.py')
FFMPEG = r'C:\ffmpeg\bin\ffmpeg.exe'
FFPROBE = r'C:\ffmpeg\bin\ffprobe.exe'
LOGF = os.path.join(WORK, 'cavlc', 'batch.log')

MOVIES = [
    ('F0146.pmf', 0x61A50, 0x6A1800), ('F0147.pmf', 0x627A0, 0x6EA000),
    ('F0148.pmf', 0x63580, 0x4D1800), ('F0149.pmf', 0x63F30, 0x4D8000),
    ('F0150.pmf', 0x648E0, 0xF6F800), ('F0151.pmf', 0x667C0, 0x91A800),
    ('F0152.pmf', 0x67A00, 0x15E7800), ('F0153.pmf', 0x6A5D0, 0x4CE000),
    ('F0154.pmf', 0x6AF70, 0x251F000), ('F0155.pmf', 0x6F9B0, 0x920800),
    ('F0156.pmf', 0x70C00, 0xB2A000), ('F0157.pmf', 0x72260, 0x184C800),
    ('F0158.pmf', 0x75300, 0xA43000), ('F0159.pmf', 0x76790, 0x266800),
    ('F0141.pmf', 0x76C60, 0x2AD1800), ('F0142.pmf', 0x7C210, 0x325C800),
    ('F0143.pmf', 0x826D0, 0xBC8800), ('F0144.pmf', 0x83E70, 0x7D3000),
    ('F0145.pmf', 0x84E20, 0x6A7800),
]

BASE_PARAMS = ("cabac=1:ref=1:bframes=0:8x8dct=0:weightp=0:aud=1:keyint=30:min-keyint=1:"
               "repeat_headers=1:nal-hrd=vbr:vbv-bufsize=4000:"
               "fps=30000/1001:overscan=crop")


def log(msg):
    print(msg, flush=True)
    with open(LOGF, 'a', encoding='utf-8') as f:
        f.write(msg + '\n')


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')


def jp_video_bytes(path):
    d = open(path, 'rb').read()[0x800:]
    n = len(d)
    i = 0
    total = 0
    while i + 4 <= n:
        if d[i:i+3] == b'\x00\x00\x01' and d[i+3] == 0xBA:
            if i + 14 > n:
                break
            i += 14 + (d[i+13] & 0x07)
            continue
        if d[i:i+3] == b'\x00\x00\x01':
            pid = d[i+3]
            plen = struct.unpack_from('>H', d, i+4)[0]
            t = 6 + plen
            if i + t > n:
                t = n - i
            if pid == 0xE0 and t >= 9:
                total += t - 9 - d[i+8]
            i += t
            continue
        j = d.find(b'\x00\x00\x01', i + 1)
        if j < 0:
            break
        i = j
    return total


def duration_of(path):
    r = run([FFPROBE, '-hide_banner', '-v', 'error', '-show_entries', 'format=duration',
             '-of', 'default=nokey=1:noprint_wrappers=1', path])
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def encode(cn, es, kbps, maxrate):
    return run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-i', cn,
                '-map', '0:v:0', '-c:v', 'libx264', '-profile:v', 'main', '-level', '2.1',
                '-pix_fmt', 'yuv420p', '-x264-params', BASE_PARAMS,
                '-b:v', '%dk' % kbps, '-maxrate', '%dk' % maxrate, '-bufsize', '2500k',
                '-r', '30000/1001', '-an', es])


def ffprobe_frames(path):
    r = run([FFPROBE, '-hide_banner', '-v', 'error', '-count_frames', '-select_streams', 'v:0',
             '-show_entries', 'stream=nb_read_frames', '-of', 'default=nokey=1:noprint_wrappers=1', path])
    out = r.stdout.strip()
    return int(out) if out.isdigit() else -1


def process(name, lba, size, iso):
    tag = name[:-4]
    log('==== %s (lba=0x%X size=%d)' % (name, lba, size))
    jp = os.path.join(JP_DIR, name)
    if not os.path.exists(jp) or os.path.getsize(jp) != size:
        iso.seek(lba * 2048)
        data = iso.read(size)
        if len(data) != size:
            log('  ERROR short read')
            return False
        open(jp, 'wb').write(data)
    vbytes = jp_video_bytes(jp)
    cn = os.path.join(CN_DIR, name)
    dur = duration_of(cn)
    if dur <= 0:
        dur = ffprobe_frames(cn) * 1001 / 30000.0
    budget_kbps = int(vbytes * 8 / max(dur, 1) / 1000 * 0.95)
    log('  jp_video=%d bytes dur=%.2fs budget=%d kbps' % (vbytes, dur, budget_kbps))
    es = os.path.join(OUT_DIR, tag + '.h264')
    out = os.path.join(OUT_DIR, name)
    factor = 1.0
    for attempt in range(4):
        kbps = max(400, int(budget_kbps * factor))
        maxrate = int(kbps * 1.08)
        r = encode(cn, es, kbps, maxrate)
        if r.returncode != 0:
            log('  ERROR encode: %s' % r.stderr[-300:])
            return False
        r = run([sys.executable, MUX, '--jp', jp, '--es', es, '--out', out])
        if r.returncode == 0 and os.path.exists(out):
            break
        msg = (r.stdout + r.stderr).strip().splitlines()
        tail = msg[-1] if msg else ''
        log('  mux attempt %d failed (kbps=%d): %s' % (attempt + 1, kbps, tail))
        if 'needs' in tail and 'packs' in tail:
            factor *= 0.88
            continue
        return False
    if not os.path.exists(out):
        log('  ERROR no output')
        return False
    if os.path.getsize(out) != size:
        log('  ERROR size %d != %d' % (os.path.getsize(out), size))
        return False
    r = run([FFMPEG, '-hide_banner', '-v', 'error', '-i', out, '-f', 'null', '-'])
    if r.returncode != 0 or r.stderr.strip():
        log('  ERROR decode: %s' % r.stderr[-300:])
        return False
    fr, er = ffprobe_frames(out), ffprobe_frames(es)
    if fr != er or fr <= 0:
        log('  ERROR frames %d vs %d' % (fr, er))
        return False
    log('  OK size=%d frames=%d kbps=%d' % (size, fr, kbps))
    return True


def main(only=None):
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(JP_DIR, exist_ok=True)
    iso = open(ISO, 'rb')
    ok = 0
    for name, lba, size in MOVIES:
        if only and name not in only:
            continue
        if process(name, lba, size, iso):
            ok += 1
    iso.close()
    log('DONE ok=%d' % ok)


if __name__ == '__main__':
    main(set(sys.argv[1:]) if len(sys.argv) > 1 else None)
