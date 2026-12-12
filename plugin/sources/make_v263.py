# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 263').replace('v226 (keep driver ret; gallery fix)',
                                               'v263 (log raw lp words)')
src = src.replace('static int cn_umd_devctl(',
                  'static volatile unsigned int lpw_n;\n'
                  'static int cn_umd_devctl(', 1)
old = '''			unsigned int e = s + cn_lba_size[i];
			if (off >= s && off < e) {'''
new = '''			unsigned int e = s + cn_lba_size[i];
			if (off >= s && off < e) {
				if (lpw_n < 40) {
					unsigned int *lp = (unsigned int *)indata;
					lg_hex("lp_i=", (unsigned int)i);
					lg_hex("lp_rel=", off - s);
					lg_hex("lp_len=", (unsigned int)outlen);
					lg_hex("lp_cmd=", cmd);
					lg_hex("lp0=", lp[0]);
					lg_hex("lp1=", lp[1]);
					lg_hex("lp2=", lp[2]);
					lg_hex("lp3=", lp[3]);
					lg_hex("lp4=", lp[4]);
					lg_hex("lp5=", lp[5]);
					lg_hex("lp6=", lp[6]);
					lg_hex("lp7=", lp[7]);
					lpw_n = lpw_n + 1;
				}'''
assert old in src, 'anchor not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v263.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v263 ok')
