# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v210.c', encoding='utf-8').read()
src = src.replace('1, 210', '1, 214').replace('v210 (substitute header sector only)',
                                               'v214 (capture JP and CN PMF headers)')
src = src.replace('static volatile unsigned int d_match_n;',
                  'static volatile unsigned int d_match_n;\n'
                  'static volatile unsigned char d_hdr_jp[64];\n'
                  'static volatile unsigned char d_hdr_cn[64];\n'
                  'static volatile unsigned int d_hdr_n;')
# capture instead of substitute: replace file-read+overwrite with capture-only
old = '''				if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);
					if (got > 0) ret = got;'''
new = '''				if (d_fd >= 0) {
					int got;
					unsigned int q;
					if (d_hdr_n == 0) {
						volatile unsigned char *src2 = (volatile unsigned char *)outdata;
						for (q = 0; q < 64; q++) d_hdr_jp[q] = src2[q];
						sceIoLseek(d_fd, 0, 0);
						got = sceIoRead(d_fd, (void *)d_hdr_cn, 64);
						(void)got;
						d_hdr_n = 1;
						sceKernelDcacheWritebackAll();
					}
					(void)got;'''
assert old in src
src = src.replace(old, new, 1)
src = src.replace('''	lg_hex("u_match=", (unsigned int)&d_match_n);''',
                  '''	lg_hex("u_match=", (unsigned int)&d_match_n);
	lg_hex("u_jp=", (unsigned int)d_hdr_jp);
	lg_hex("u_cn=", (unsigned int)d_hdr_cn);''')
io.open(BASE + r'\main_v214.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v214 ok')
