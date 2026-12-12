# -*- coding: utf-8 -*-
import io

P = r'D:\ds工作区\p2umd\work\muxer\mux_pmf.py'
s = io.open(P, encoding='utf-8').read()

# 1) globals + helper
old = 'STAMP_EVERY = 16'
new = 'STAMP_EVERY = 16\nPTS_TAB = None\n\n\ndef pts_of(au):\n    if PTS_TAB is not None and 0 <= au < len(PTS_TAB) and PTS_TAB[au] is not None:\n        return int(PTS_TAB[au])\n    return FIRST_PTS + TICKS_PER_FRAME * au'
assert old in s
s = s.replace(old, new, 1)

# 2) load table in mux()
old = "    audio = parse_audio(jp)"
new = ("    global PTS_TAB\n"
       "    _pt = __import__('os').environ.get('PTS_TABLE', '') or ''\n"
       "    if _pt:\n"
       "        PTS_TAB = json.load(open(_pt))\n"
       "        print('PTS_TABLE loaded:', len(PTS_TAB))\n"
       "    audio = parse_audio(jp)")
assert old in s
s = s.replace(old, new, 1)

# 3) use JP stamps when table provided
old = "        elif k_at is not None and chunk[k_at] >= last_stamped + STAMP_EVERY:"
new = ("        elif k_at is not None and PTS_TAB is not None and 0 <= chunk[k_at] < len(PTS_TAB) and PTS_TAB[chunk[k_at]] is not None:\n"
       "            hlen = 10\n"
       "            stamp = True\n"
       "        elif k_at is not None and chunk[k_at] >= last_stamped + STAMP_EVERY:")
assert old in s
s = s.replace(old, new, 1)

# 4) refs use pts_of
old = "        refs.append(FIRST_PTS + TICKS_PER_FRAME * cur)"
new = "        refs.append(pts_of(cur))"
assert old in s
s = s.replace(old, new, 1)

# 5) stamped value uses pts_of(au)
old = "        pts = FIRST_PTS + TICKS_PER_FRAME * ai"
new = "        pts = pts_of(ai)"
assert old in s
s = s.replace(old, new, 1)

io.open(P, 'w', encoding='utf-8', newline='\n').write(s)
print('muxer PTS_TABLE support added')
