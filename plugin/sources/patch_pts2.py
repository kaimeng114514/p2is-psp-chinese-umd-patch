# -*- coding: utf-8 -*-
import io

P = r'D:\ds工作区\p2umd\work\muxer\mux_pmf.py'
s = io.open(P, encoding='utf-8').read()

old = """        if first:
            hlen = 13 + first_extra
            assert k_at == 0
            stamp = True
        elif k_at is not None and PTS_TAB is not None and 0 <= chunk[k_at] < len(PTS_TAB) and PTS_TAB[chunk[k_at]] is not None:
            hlen = 10
            stamp = True
        elif k_at is not None and chunk[k_at] >= last_stamped + STAMP_EVERY:
            hlen = 10
            stamp = True"""
new = """        if PTS_TAB is not None:
            has_tab = (k_at is not None and 0 <= chunk[k_at] < len(PTS_TAB)
                       and PTS_TAB[chunk[k_at]] is not None)
            if first:
                hlen = (13 + first_extra) if (0 < len(PTS_TAB) and PTS_TAB[0] is not None) else first_extra
                assert k_at == 0
                stamp = (0 < len(PTS_TAB) and PTS_TAB[0] is not None)
            elif has_tab and chunk[k_at] > last_stamped:
                hlen = 10
                stamp = True
        elif first:
            hlen = 13 + first_extra
            assert k_at == 0
            stamp = True
        elif k_at is not None and chunk[k_at] >= last_stamped + STAMP_EVERY:
            hlen = 10
            stamp = True"""
assert old in s
s = s.replace(old, new, 1)

# after stamping, always update last_stamped when a stamp occurred (existing code does that?)
io.open(P, 'w', encoding='utf-8', newline='\n').write(s)
print('muxer: table-only stamping')
