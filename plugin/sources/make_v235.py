# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 235').replace('v226 (keep driver ret; gallery fix)',
                                               'v235 (log cold/warm read sequences)')
src = src.replace('static int cn_umd_devctl(',
                  'static volatile unsigned int rq_n;\nstatic volatile unsigned int run_n;\nstatic int cn_umd_devctl(', 1)
old = '''					got = sceIoRead(d_fd, outdata, (int)want);'''
new = '''					got = sceIoRead(d_fd, outdata, (int)want);
					if (rq_n < 4000) {
						if (rel == 0) {
							run_n = run_n + 1;
							lg_hex("rq_run=", run_n);
						}
						lg_hex("rq_i=", (unsigned int)i);
						lg_hex("rq_rel=", rel);
						lg_hex("rq_len=", want);
						lg_hex("rq_got=", (unsigned int)got);
						rq_n = rq_n + 1;
					}'''
assert old in src, 'anchor not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v235.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v235 ok')
