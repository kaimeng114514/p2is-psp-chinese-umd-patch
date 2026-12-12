# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 265').replace('v226 (keep driver ret; gallery fix)',
                                               'v265 (kernel RAM head cache, preload at start)')
extra = r'''
/* ---- head cache in kernel RAM (v265) ---- */
#define HC_SIZE 0x4000
static unsigned char *hc_buf;
static volatile int hc_ok;
static volatile int hc_idx = -1;

static int hc_movie_idx(void)
{
	int i;
	if (hc_idx >= 0) return hc_idx;
	for (i = 0; i < CN_MOVIE_LBA_N; i++) {
		const char *n = cn_lba_name[i];
		if (n[0] == 'F' && n[1] == '0' && n[2] == '1' && n[3] == '4' && n[4] == '1') {
			hc_idx = i;
			return i;
		}
	}
	hc_idx = -2;
	return -1;
}

static void hc_load(void)
{
	char path[40];
	const char *pre = "ms0:/P2CN/movie/";
	int i = hc_movie_idx(), k = 0, j, fd, got;
	SceUID uid;
	unsigned int base;
	if (i < 0) return;
	uid = sceKernelAllocPartitionMemory(2, "hcache", 0, HC_SIZE + 0x100, 0);
	if (uid < 0) { lg_hex("hc_alloc=", (unsigned int)uid); return; }
	base = (unsigned int)sceKernelGetBlockHeadAddr(uid);
	hc_buf = (unsigned char *)base;
	{
		const char *nm = cn_lba_name[i];
		for (j = 0; pre[j]; j++) path[k++] = pre[j];
		for (j = 0; nm[j] && k < 38; j++) path[k++] = nm[j];
		path[k] = 0;
	}
	fd = sceIoOpen(path, 1, 0);
	if (fd < 0) { lg_hex("hc_open=", (unsigned int)fd); return; }
	got = sceIoRead(fd, hc_buf, HC_SIZE);
	sceIoClose(fd);
	lg_hex("hc_got=", (unsigned int)got);
	if (got == HC_SIZE) hc_ok = 1;
}
'''
marker = 'static int cn_umd_devctl('
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
# serve cached reads without FS I/O
old = '''				if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);'''
new = '''				if (hc_ok && i == hc_idx && (unsigned long long)rel + want <= HC_SIZE) {
					unsigned int q;
					for (q = 0; q < want; q++) ((unsigned char *)outdata)[q] = hc_buf[rel + q];
				} else if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);'''
assert old in src, 'anchor2 not found'
src = src.replace(old, new, 1)
# call hc_load at end of pspsys handler (after installs)
old2 = '''		if (base) {
			lg_hex("uhook=", (unsigned int)hook_umd_driver());'''
new2 = '''		if (base) {
			lg_hex("uhook=", (unsigned int)hook_umd_driver());
			hc_load();'''
assert old2 in src
src = src.replace(old2, new2, 1)
io.open(BASE + r'\main_v265.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v265 ok')
