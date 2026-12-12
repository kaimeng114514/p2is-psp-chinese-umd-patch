# -*- coding: utf-8 -*-
import io

P = r'D:\ds工作区\p2umd\work\muxer\mux_pmf.py'
s = io.open(P, encoding='utf-8').read()

# 1) compute JP chunk start packs when JP_ALIGN is set
old = """    # ---- interleave audio packs by PTS
    audio_i, n_audio_packs = 0, 0"""
new = """    # ---- JP pack alignment: chunk starts at the same pack indices as JP
    jp_starts = None
    if _os.environ.get('JP_ALIGN', '') == '1':
        jp_starts = []
        n_jp = (len(jp) - 0x800) // PACK
        for i in range(n_jp):
            p = jp[0x800 + i * PACK:0x800 + (i + 1) * PACK]
            if p.find(b'\\x00\\x00\\x01\\xbf', 14) >= 0:
                jp_starts.append(i)
        print('JP_ALIGN: %d chunk starts' % len(jp_starts))

    # ---- interleave audio packs by PTS
    audio_i, n_audio_packs = 0, 0"""
assert old in s
s = s.replace(old, new, 1)

# 2) insert padding packs before each chunk to hit JP start positions
old = """    for idx, p in enumerate(video_packs):
        if idx:
            while audio_i < len(audio) and audio[audio_i][0] <= video_refs[idx]:
                emit_audio()
        abs_of_video.append(len(stream))
        stream.append(p)"""
new = """    chunk_first = {}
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
                while len(stream) < target:
                    pp = pack_header()
                    left = PACK - len(pp)
                    pp += padding_pes(left)
                    assert len(pp) == PACK
                    stream.append(pp)
        abs_of_video.append(len(stream))
        stream.append(p)"""
assert old in s
s = s.replace(old, new, 1)

io.open(P, 'w', encoding='utf-8', newline='\n').write(s)
print('muxer aligned mode added')
