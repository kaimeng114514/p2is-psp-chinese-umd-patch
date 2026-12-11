# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v245.c', encoding='utf-8').read()
src = src.replace('1, 245', '1, 249').replace('v245 (passthrough small/header reads)',
                                               'v249 (passthrough first 32 reads per movie)')
src = src.replace('static int cn_umd_devctl(',
                  'static unsigned char skip_cnt[32];\nstatic int cn_umd_devctl(', 1)
old = '''			unsigned int e = s + cn_lba_size[i];
			if (off >= s && off < e) {'''
new = '''			unsigned int e = s + cn_lba_size[i];
			if (off >= s && off < e && i < 32 && skip_cnt[i] < 32) {
				skip_cnt[i]++;
			} else if (off >= s && off < e) {'''
assert old in src, 'anchor not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v249.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v249 ok')
