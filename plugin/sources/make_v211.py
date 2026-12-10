# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v206.c', encoding='utf-8').read()
src = src.replace('1, 206', '1, 211').replace('v206 (sub fix: return bytes read)',
                                               'v211 (garbage video probe)')
old = '''					got = sceIoRead(d_fd, outdata, (int)want);
					if (got > 0) ret = got;'''
new = '''					if (rel == 0) {
						got = sceIoRead(d_fd, outdata, (int)want);
					} else {
						unsigned int q;
						volatile unsigned char *pp = (volatile unsigned char *)outdata;
						for (q = 0; q < want; q++) pp[q] = 0xAA;
						got = (int)want;
					}
					if (got > 0) ret = got;'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v211.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v211 ok')
