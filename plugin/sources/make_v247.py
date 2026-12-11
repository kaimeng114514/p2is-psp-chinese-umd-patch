# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v245.c', encoding='utf-8').read()
src = src.replace('1, 245', '1, 247').replace('v245 (passthrough small/header reads)',
                                               'v247 (log cmd of movie reads)')
src = src.replace('static int cn_umd_devctl(',
                  'static volatile unsigned int c_n;\nstatic int cn_umd_devctl(', 1)
# log every devctl that touches a movie range, with cmd, before substitution decision
old = '''	n = d_cnt;
	if (n < 32) {'''
new = '''	n = d_cnt;
	/* log movie-range devctl calls with command id */
	if (ret >= 0 && indata && outdata && outlen > 0 && c_n < 300) {
		unsigned int offl = d_offset((unsigned int)indata);
		int il;
		for (il = 0; il < CN_MOVIE_LBA_N; il++) {
			unsigned int sl = cn_lba_top[il] * 2048u;
			unsigned int el = sl + cn_lba_size[il] * 2048u;
			if (offl >= sl && offl < el) {
				lg_hex("c_cmd=", cmd);
				lg_hex("c_rel=", offl - sl);
				lg_hex("c_len=", (unsigned int)outlen);
				c_n = c_n + 1;
				break;
			}
		}
	}
	if (n < 32) {'''
assert old in src, 'anchor not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v247.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v247 ok')
