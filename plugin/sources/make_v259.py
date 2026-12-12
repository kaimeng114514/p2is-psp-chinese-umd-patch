# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 259').replace('v226 (keep driver ret; gallery fix)',
                                               'v259 (whole-buffer checksum compare)')
src = src.replace('static int cn_umd_devctl(',
                  'static volatile unsigned int ck_n;\n'
                  'static int cn_umd_devctl(', 1)
old = '''					got = sceIoRead(d_fd, outdata, (int)want);'''
new = '''					{
						unsigned int s_pre = 0, s_post = 0, q;
						unsigned char *bp = (unsigned char *)outdata;
						for (q = 0; q < want; q++) s_pre = s_pre * 31u + bp[q];
						got = sceIoRead(d_fd, outdata, (int)want);
						for (q = 0; q < want; q++) s_post = s_post * 31u + bp[q];
						if (ck_n < 150) {
							lg_hex("ck_i=", (unsigned int)i);
							lg_hex("ck_rel=", rel);
							lg_hex("ck_len=", want);
							lg_hex("ck_pre=", s_pre);
							lg_hex("ck_post=", s_post);
							ck_n = ck_n + 1;
						}
					}'''
assert old in src, 'anchor not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v259.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v259 ok')
