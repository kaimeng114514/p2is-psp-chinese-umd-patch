# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 229').replace('v226 (keep driver ret; gallery fix)',
                                               'v229 (log thread id of movie reads)')
src = src.replace('static int cn_umd_devctl(',
                  'extern int sceKernelGetThreadId(void);\n'
                  'static volatile unsigned int th_n;\n'
                  'static int cn_umd_devctl(', 1)
old = '''			if (off >= s && off < e) {'''
new = '''			if (off >= s && off < e) {
				if (th_n < 80) {
					lg_hex("t_i=", (unsigned int)i);
					lg_hex("t_rel=", off - s);
					lg_hex("t_len=", (unsigned int)outlen);
					lg_hex("t_th=", (unsigned int)sceKernelGetThreadId());
					th_n = th_n + 1;
				}'''
assert old in src, 'anchor not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v229.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v229 ok')
