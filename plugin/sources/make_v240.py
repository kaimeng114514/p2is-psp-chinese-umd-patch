# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 240').replace('v226 (keep driver ret; gallery fix)',
                                               'v240 (dump sceMpeg_library module)')
extra = r'''
/* ---- dump sceMpeg_library (v240, read-only) ---- */
static volatile unsigned int mpl_addr;
static volatile unsigned int mpl_size;
static volatile int mpl_dumped;

static void dump_mpl(void)
{
	char path[40];
	const char *pre = "ms0:/P2CN/mpeg.bin";
	int i, fd;
	unsigned int off = 0;
	unsigned int addr = mpl_addr;
	unsigned int size = mpl_size;
	for (i = 0; pre[i]; i++) path[i] = pre[i];
	path[i] = 0;
	if (!addr || !size || size > 0x100000u) { lg_hex("dump_bad=", size); mpl_dumped = 1; return; }
	fd = sceIoOpen(path, 0x602, 0777);
	if (fd < 0) { lg_hex("dump_open=", (unsigned int)fd); mpl_dumped = 1; return; }
	while (off < size) {
		unsigned int chunk = size - off;
		int w;
		if (chunk > 0x8000u) chunk = 0x8000u;
		w = sceIoWrite(fd, (void *)(addr + off), (int)chunk);
		if (w <= 0) { lg_hex("dump_wr=", (unsigned int)w); break; }
		off += (unsigned int)w;
	}
	sceIoClose(fd);
	mpl_dumped = 1;
	lg_hex("dump_off=", off);
	lg_hex("dump_size=", size);
}
'''
marker = 'static int cn_umd_devctl('
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
old = '''	if (mod && k_streq(mod->modname, "pspsys") && !installed) {'''
new = '''	if (mod && k_streq(mod->modname, "sceMpeg_library")) {
		mpl_addr = mod->text_addr;
		mpl_size = mod->text_size;
	}
	if (mod && k_streq(mod->modname, "pspsys") && !installed) {'''
assert old in src
src = src.replace(old, new, 1)
old2 = '''			if (off >= s && off < e) {'''
new2 = '''			if (off >= s && off < e) {
				if (mpl_addr && !mpl_dumped) dump_mpl();'''
assert old2 in src
src = src.replace(old2, new2, 1)
io.open(BASE + r'\main_v240.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v240 ok')
