# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 256').replace('v226 (keep driver ret; gallery fix)',
                                               'v256 (preload first 16KB of movies to RAM)')
extra = r'''
/* ---- preloaded head cache (v256) ---- */
#define PC_SIZE 0x4000
static unsigned char pc_buf[PC_SIZE];
static volatile int pc_ok;
static volatile int pc_idx = -1;
static volatile int pc_started;

static int pc_movie_idx(void)
{
	int i;
	if (pc_idx >= 0) return pc_idx;
	for (i = 0; i < CN_MOVIE_LBA_N; i++) {
		const char *n = cn_lba_name[i];
		if (n[0] == 'F' && n[1] == '0' && n[2] == '1' && n[3] == '4' && n[4] == '1') {
			pc_idx = i;
			return i;
		}
	}
	pc_idx = -2;
	return -1;
}

static void pc_preload(void)
{
	char path[40];
	const char *pre = "ms0:/P2CN/movie/";
	int i = pc_movie_idx(), k = 0, j, fd, got;
	pc_started = 1;
	if (i < 0) return;
	{
		const char *nm = cn_lba_name[i];
		for (j = 0; pre[j]; j++) path[k++] = pre[j];
		for (j = 0; nm[j] && k < 38; j++) path[k++] = nm[j];
		path[k] = 0;
	}
	fd = sceIoOpen(path, 1, 0);
	if (fd < 0) { lg_hex("pc_open=", (unsigned int)fd); return; }
	got = sceIoRead(fd, pc_buf, PC_SIZE);
	sceIoClose(fd);
	lg_hex("pc_got=", (unsigned int)got);
	if (got == PC_SIZE) pc_ok = 1;
}
'''
marker = 'static int cn_umd_devctl('
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
# trigger preload once at first devctl call, and serve cached bytes without ms0 I/O
old = '''				if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);'''
new = '''				if (pc_ok && i == pc_idx && (unsigned long long)rel + want <= PC_SIZE) {
					unsigned int q;
					for (q = 0; q < want; q++) ((unsigned char *)outdata)[q] = pc_buf[rel + q];
				} else if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);'''
assert old in src, 'anchor not found'
src = src.replace(old, new, 1)
# call preload at function entry (before d_orig)
old2 = '''	ret = d_orig(arg, devname, cmd, indata, inlen, outdata, outlen);'''
new2 = '''	if (!pc_started) pc_preload();
	ret = d_orig(arg, devname, cmd, indata, inlen, outdata, outlen);'''
assert old2 in src
src = src.replace(old2, new2, 1)
io.open(BASE + r'\main_v256.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v256 ok')
