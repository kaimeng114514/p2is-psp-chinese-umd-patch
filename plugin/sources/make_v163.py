# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v69.c', encoding='utf-8').read()
src = src.replace('1, 69', '1, 163').replace('P2CN Patch v69', 'P2CN Patch v163')
old = 'while ((off = seg_find(seg[k] + scan, len[k] - scan, "pack/%s", 7)) >= 0) {'
new = 'while (0 && (off = seg_find(seg[k] + scan, len[k] - scan, "pack/%s", 7)) >= 0) {'
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v163.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v163 written')
