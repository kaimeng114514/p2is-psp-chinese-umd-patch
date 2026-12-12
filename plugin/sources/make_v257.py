# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 257').replace('v226 (keep driver ret; gallery fix)',
                                               'v257 (ms0 IO but discard data)')
extra = r'''
/* dummy sink for v257: perform the ms0 read but discard the result */
static unsigned char rd_dummy[0x1000];
'''
marker = 'static int cn_umd_devctl('
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
old = '''					got = sceIoRead(d_fd, outdata, (int)want);'''
new = '''					{
						unsigned int left = want, off2 = 0;
						got = 0;
						while (left > 0) {
							unsigned int chunk = left > sizeof(rd_dummy) ? sizeof(rd_dummy) : left;
							int r2 = sceIoRead(d_fd, rd_dummy, (int)chunk);
							if (r2 <= 0) break;
							got += r2;
							off2 += (unsigned int)r2;
							left -= (unsigned int)r2;
						}
						(void)off2;
					}'''
assert old in src, 'anchor not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v257.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v257 ok')
