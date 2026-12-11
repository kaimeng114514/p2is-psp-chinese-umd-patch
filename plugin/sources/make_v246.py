# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v245.c', encoding='utf-8').read()
src = src.replace('1, 245', '1, 246').replace('v245 (passthrough small/header reads)',
                                               'v246 (log reads with small-passthrough)')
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
assert old in src
src = src.replace(old, new, 1)
# also log passthrough small reads (not substituted)
old2 = '''	if (ret >= 0 && indata && outdata && outlen > 0x800 &&'''
new2 = '''	if (ret >= 0 && indata && outdata && outlen > 0 && outlen <= 0x800 &&
	    (cmd == 0x01E380C0u || cmd == 0x01F200A1u || cmd == 0x01F200A2u)) {
		unsigned int offp = d_offset((unsigned int)indata);
		int ip;
		for (ip = 0; ip < CN_MOVIE_LBA_N; ip++) {
			unsigned int sp = cn_lba_top[ip] * 2048u;
			unsigned int ep = sp + cn_lba_size[ip] * 2048u;
			if (offp >= sp && offp < ep) {
				if (rq_n < 4000) {
					lg_hex("rq_small_rel=", offp - sp);
					lg_hex("rq_small_len=", (unsigned int)outlen);
					rq_n = rq_n + 1;
				}
				break;
			}
		}
	}
	if (ret >= 0 && indata && outdata && outlen > 0x800 &&'''
assert old2 in src
src = src.replace(old2, new2, 1)
io.open(BASE + r'\main_v246.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v246 ok')
