# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 274').replace('v226 (keep driver ret; gallery fix)',
                                               'v274 (late driver probe)')
extra = r'''
/* ---- driver name probe (v273, read-only) ---- */
extern unsigned int sctrlHENFindDriver(const char *drvname);
static volatile int dp_done;

static void dp_probe(void)
{
	static const char *names[] = {
		"umd", "isofs", "iso9660", "umd9660", "sceUmd9660",
		"disc0", "umd0", "iso", "fatms0", "ms0", "lcd", "ldisc"
	};
	int i;
	dp_done = 1;
	for (i = 0; i < 12; i++) {
		unsigned int d = sctrlHENFindDriver(names[i]);
		if (d) {
			unsigned int f = *(volatile unsigned int *)(d + 16);
			lg_hex("dp_name_i=", (unsigned int)i);
			lg_hex("dp_drv=", d);
			lg_hex("dp_funcs=", f);
			if (f) {
				lg_hex("dp_open=", *(volatile unsigned int *)(f + 8));
				lg_hex("dp_read=", *(volatile unsigned int *)(f + 16));
				lg_hex("dp_devctl=", *(volatile unsigned int *)(f + 80));
			}
		}
	}
	lg_s("dp_done");
}
'''
marker = 'static int cn_umd_devctl('
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
old = '''			if (off >= s && off < e) {'''
new = '''			if (off >= s && off < e && !dp_done) dp_probe();
			if (off >= s && off < e) {'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v274.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v274 ok')
