# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v201.c', encoding='utf-8').read()
src = src.replace('1, 201', '1, 202').replace('v201 (umd driver IoDevctl hook -> ms0 movies)',
                                               'v202 (substitution diagnostics)')
src = src.replace('''static int d_fd = -1, d_fi = -1;''','''static int d_fd = -1, d_fi = -1;
static volatile unsigned int d_sub_n;
static volatile unsigned int d_sub[16 * 4];''')
src = src.replace('''				if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);
					if (got > 0) ret = got;
				}''','''				if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);
					if (got > 0) ret = got;
					if (d_sub_n < 16) {
						d_sub[d_sub_n * 4 + 0] = (unsigned int)i;
						d_sub[d_sub_n * 4 + 1] = rel;
						d_sub[d_sub_n * 4 + 2] = (unsigned int)got;
						d_sub[d_sub_n * 4 + 3] = (unsigned int)d_fd;
						d_sub_n++;
					}
				} else if (d_sub_n < 16) {
					d_sub[d_sub_n * 4 + 0] = (unsigned int)i;
					d_sub[d_sub_n * 4 + 1] = (unsigned int)d_fd;
					d_sub[d_sub_n * 4 + 2] = 0xFFFFFFFFu;
					d_sub[d_sub_n * 4 + 3] = 0;
					d_sub_n++;
				}''')
src = src.replace('''	lg_s("u_hooked");''','''	{
		int tfd = sceIoOpen("ms0:/P2CN/movie/F0141.pmf", 1, 0);
		lg_hex("u_tfd=", (unsigned int)tfd);
		if (tfd >= 0) sceIoClose(tfd);
	}
	lg_hex("u_sub=", (unsigned int)d_sub);
	lg_s("u_hooked");''')
io.open(BASE + r'\main_v202.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v202 written ok')
