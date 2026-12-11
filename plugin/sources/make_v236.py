# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 236').replace('v226 (keep driver ret; gallery fix)',
                                               'v236 (memory-only module name capture)')
# capture names in handler (no I/O)
old = '''		if (base) {'''
new = '''		if (base) {
			/* memory-only module name capture (no file I/O in module-start context) */
			/* (names captured for all modules below) */'''
# add capture at top of handler body
old2 = '''	if (mod && k_streq(mod->modname, "pspsys") && !installed) {'''
new2 = '''	if (mod && mc_n < 100) {
		int mi;
		for (mi = 0; mi < 27 && mod->modname[mi]; mi++) mc_buf[mc_n * 28 + mi] = mod->modname[mi];
		mc_buf[mc_n * 28 + mi] = 0;
		mc_n = mc_n + 1;
	}
	if (mod && k_streq(mod->modname, "pspsys") && !installed) {'''
assert old2 in src
src = src.replace(old2, new2, 1)
src = src.replace('static int cn_umd_devctl(',
                  'static volatile int mc_n;\nstatic char mc_buf[100 * 28];\n'
                  'static volatile int mc_last;\n'
                  'static int cn_umd_devctl(', 1)
# dump incremental module list in devctl
old3 = '''			if (off >= s && off < e) {'''
new3 = '''			if (off >= s && off < e) {
				{
					int mi;
					for (mi = mc_last; mi < mc_n; mi++) {
						lg_s("mname:");
						lg_s(&mc_buf[mi * 28]);
					}
					if (mc_last != mc_n) lg_hex("mcount=", (unsigned int)mc_n);
					mc_last = mc_n;
				}'''
assert old3 in src
src = src.replace(old3, new3, 1)
io.open(BASE + r'\main_v236.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v236 ok')
