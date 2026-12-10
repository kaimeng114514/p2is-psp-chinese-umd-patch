# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v206.c', encoding='utf-8').read()
src = src.replace('1, 206', '1, 212').replace('v206 (sub fix: return bytes read)',
                                               'v212 (log lp_UmdLba fields for movie reads)')
src = src.replace('static volatile unsigned int d_match_n;',
                  'static volatile unsigned int d_match_n;\nstatic volatile unsigned int d_lba_n;\nstatic volatile unsigned int d_lba[8 * 8];')
old = '''			if (off >= s && off < e) {
				d_match_n++;'''
new = '''			if (off >= s && off < e) {
				d_match_n++;
				if (d_lba_n < 8) {
					volatile int *lp = (volatile int *)indata;
					int q;
					for (q = 0; q < 8; q++) d_lba[d_lba_n * 8 + q] = (unsigned int)lp[q];
					d_lba_n++;
					sceKernelDcacheWritebackAll();
				}'''
assert old in src
src = src.replace(old, new, 1)
src = src.replace('''	lg_hex("u_match=", (unsigned int)&d_match_n);''',
                  '''	lg_hex("u_match=", (unsigned int)&d_match_n);
	lg_hex("u_lba=", (unsigned int)d_lba);''')
io.open(BASE + r'\main_v212.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v212 ok')
