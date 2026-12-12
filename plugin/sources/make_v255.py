# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 255').replace('v226 (keep driver ret; gallery fix)',
                                               'v255 (compare disc vs substituted bytes)')
src = src.replace('static int cn_umd_devctl(',
                  'static volatile unsigned int cm_n;\n'
                  'static int cn_umd_devctl(', 1)
# log pre/post words at substitution site
old = '''					got = sceIoRead(d_fd, outdata, (int)want);'''
new = '''					{
						unsigned int pre0 = ((unsigned int *)outdata)[0];
						unsigned int pre1 = ((unsigned int *)outdata)[1];
						got = sceIoRead(d_fd, outdata, (int)want);
						if (cm_n < 120) {
							lg_hex("cm_i=", (unsigned int)i);
							lg_hex("cm_rel=", rel);
							lg_hex("cm_len=", want);
							lg_hex("cm_pre0=", pre0);
							lg_hex("cm_pre1=", pre1);
							lg_hex("cm_post0=", ((unsigned int *)outdata)[0]);
							lg_hex("cm_post1=", ((unsigned int *)outdata)[1]);
							cm_n = cm_n + 1;
						}
					}'''
assert old in src, 'anchor not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v255.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v255 ok')
