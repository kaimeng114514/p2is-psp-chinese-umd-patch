# -*- coding: utf-8 -*-
import io

P = r'D:\ds工作区\p2umd\work\muxer\mux_pmf.py'
s = io.open(P, encoding='utf-8').read()

old = """        if PTS_TAB is not None:
            has_tab = (k_at is not None and 0 <= chunk[k_at] < len(PTS_TAB)
                       and PTS_TAB[chunk[k_at]] is not None)
            if first:
                hlen = (13 + first_extra) if (0 < len(PTS_TAB) and PTS_TAB[0] is not None) else first_extra
                assert k_at == 0
                stamp = (0 < len(PTS_TAB) and PTS_TAB[0] is not None)
            elif has_tab and chunk[k_at] > last_stamped:
                hlen = 10
                stamp = True"""
new = """        if PTS_TAB is not None:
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
                stamp = True"""
assert old in s
s = s.replace(old, new, 1)

io.open(P, 'w', encoding='utf-8', newline='\n').write(s)
print('fixed chunk-first table lookup')
