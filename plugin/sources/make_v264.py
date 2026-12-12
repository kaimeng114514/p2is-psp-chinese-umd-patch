# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 264').replace('v226 (keep driver ret; gallery fix)',
                                               'v264 (log header-sized reads with LBA)')
src = src.replace('static int cn_umd_devctl(',
                  'static volatile unsigned int hr_n;\n'
                  'static int cn_umd_devctl(', 1)
old = '''			unsigned int e = s + cn_lba_size[i];
			if (off >= s && off < e) {'''
new = '''			unsigned int e = s + cn_lba_size[i];
			if (off >= s && off < e) {
				if (outlen <= 0x800 && hr_n < 200) {
					unsigned int *lp = (unsigned int *)indata;
					lg_hex("hr_i=", (unsigned int)i);
					lg_hex("hr_rel=", off - s);
					lg_hex("hr_len=", (unsigned int)outlen);
					lg_hex("hr_lba=", lp[2]);
					lg_hex("hr_sec=", lp[3]);
					hr_n = hr_n + 1;
				}'''
assert old in src, 'anchor not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v264.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v264 ok')
