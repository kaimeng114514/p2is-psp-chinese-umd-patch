# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v206.c', encoding='utf-8').read()
src = src.replace('1, 206', '1, 213').replace('v206 (sub fix: return bytes read)',
                                               'v213 (CN video data only, JP header)')
old = '''			if (off >= s && off < e) {
				d_match_n++;'''
new = '''			if (off >= s && off < e) {
				unsigned int relx = off - s;
				if (relx == 0) continue;
				d_match_n++;'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v213.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v213 ok')
