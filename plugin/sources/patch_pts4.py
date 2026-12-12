# -*- coding: utf-8 -*-
import io

P = r'D:\ds工作区\p2umd\work\muxer\mux_pmf.py'
s = io.open(P, encoding='utf-8').read()

old = """    def next_due(p):
        for k in range(len(offs)):
            if offs[k] > p and chunk[k] >= last_stamped + STAMP_EVERY:
                return offs[k]
        return None"""
new = """    def need_stamp(k):
        if PTS_TAB is not None:
            au = chunk[k]
            return (0 <= au < len(PTS_TAB)) and (PTS_TAB[au] is not None) and au > last_stamped
        return chunk[k] >= last_stamped + STAMP_EVERY

    def next_due(p):
        for k in range(len(offs)):
            if offs[k] > p and need_stamp(k):
                return offs[k]
        return None"""
assert old in s
s = s.replace(old, new, 1)

io.open(P, 'w', encoding='utf-8', newline='\n').write(s)
print('next_due honors PTS table')
