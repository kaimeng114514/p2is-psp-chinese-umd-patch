# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 272').replace('v226 (keep driver ret; gallery fix)',
                                               'v272 (read into private staging then copy)')
extra = r'''
/* private staging buffer (v272) */
static unsigned char *stg2;
static volatile int stg2_ok;
'''
marker = 'static int cn_umd_devctl('
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
old0 = '''		if (base) {
			lg_hex("uhook=", (unsigned int)hook_umd_driver());'''
new0 = '''		if (base) {
			{
				SceUID su = sceKernelAllocPartitionMemory(2, "stg2", 0, 0x10000 + 0x100, 0);
				if (su >= 0) { stg2 = (unsigned char *)sceKernelGetBlockHeadAddr(su); stg2_ok = 1; }
				lg_hex("stg2=", (unsigned int)su);
			}
			lg_hex("uhook=", (unsigned int)hook_umd_driver());'''
assert old0 in src
src = src.replace(old0, new0, 1)
old = '''				if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);'''
new = '''				if (d_fd >= 0 && stg2_ok && want <= 0x10000u) {
					int got;
					unsigned int q;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, stg2, (int)want);
					for (q = 0; q < want; q++) ((unsigned char *)outdata)[q] = stg2[q];
				} else if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);'''
assert old in src, 'anchor2'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v272.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v272 ok')
