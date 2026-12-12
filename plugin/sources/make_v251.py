# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 251').replace('v226 (keep driver ret; gallery fix)',
                                               'v251 (thread id logging, 1500 reads)')
src = src.replace('static int cn_umd_devctl(',
                  'extern int sceKernelGetThreadId(void);\n'
                  'static volatile unsigned int td_n;\n'
                  'static int cn_umd_devctl(', 1)
old = '''			unsigned int e = s + cn_lba_size[i];
			if (off >= s && off < e) {'''
new = '''			unsigned int e = s + cn_lba_size[i];
			if (off >= s && off < e) {
				if (td_n < 1500) {
					lg_hex("td_i=", (unsigned int)i);
					lg_hex("td_rel=", off - s);
					lg_hex("td_len=", (unsigned int)outlen);
					lg_hex("td_th=", (unsigned int)sceKernelGetThreadId());
					td_n = td_n + 1;
				}'''
assert old in src, 'anchor not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v251.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v251 ok')
