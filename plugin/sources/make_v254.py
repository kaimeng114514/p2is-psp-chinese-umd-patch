# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 254').replace('v226 (keep driver ret; gallery fix)',
                                               'v254 (timing measurement of reads)')
src = src.replace('static int cn_umd_devctl(',
                  'extern unsigned int sceKernelGetSystemTimeLow(void);\n'
                  'static volatile unsigned int tm_n;\n'
                  'static int cn_umd_devctl(', 1)
# measure disc read time
old = '''	ret = d_orig(arg, devname, cmd, indata, inlen, outdata, outlen);'''
new = '''	{
		unsigned int t0 = sceKernelGetSystemTimeLow();
		ret = d_orig(arg, devname, cmd, indata, inlen, outdata, outlen);
		t_disc = sceKernelGetSystemTimeLow() - t0;
	}'''
assert old in src
src = src.replace(old, new, 1)
# declare t_disc before function
src = src.replace('static volatile unsigned int tm_n;',
                  'static volatile unsigned int tm_n;\nstatic volatile unsigned int t_disc;', 1)
# measure ms0 read time and log
old2 = '''				if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);'''
new2 = '''				if (d_fd >= 0) {
					int got;
					unsigned int tm0 = sceKernelGetSystemTimeLow();
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);
					{
						unsigned int t_ms0 = sceKernelGetSystemTimeLow() - tm0;
						if (tm_n < 200) {
							lg_hex("tm_i=", (unsigned int)i);
							lg_hex("tm_rel=", rel);
							lg_hex("tm_len=", want);
							lg_hex("tm_disc=", t_disc);
							lg_hex("tm_ms0=", t_ms0);
							tm_n = tm_n + 1;
						}
					}'''
assert old2 in src
src = src.replace(old2, new2, 1)
io.open(BASE + r'\main_v254.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v254 ok')
