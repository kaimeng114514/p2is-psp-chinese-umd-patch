# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 270').replace('v226 (keep driver ret; gallery fix)',
                                               'v270 (fixed prefetch loop)')
extra = r'''
/* ---- prefetch thread + ring buffer (v269) ---- */
#define RING_SIZE 0x200000u
#define RING_CHUNK 0x10000u
static unsigned char *ring_buf;
static volatile int ring_ok;
static volatile int ring_started;
static volatile unsigned int ring_written;   /* bytes written sequentially */
static volatile unsigned int ring_served;    /* highest end-offset served */
static volatile unsigned int ring_size_file;

static unsigned int ring_file_idx(void)
{
	int i;
	for (i = 0; i < CN_MOVIE_LBA_N; i++) {
		const char *n = cn_lba_name[i];
		if (n[0] == 'F' && n[1] == '0' && n[2] == '1' && n[3] == '4' && n[4] == '1') return i;
	}
	return -1;
}

static int ring_thread(SceSize args, void *argp)
{
	char path[40];
	const char *pre = "ms0:/P2CN/movie/";
	int i = ring_file_idx(), k = 0, j, fd, n;
	unsigned int pos = 0;
	(void)args; (void)argp;
	if (i < 0) return 0;
	{
		const char *nm = cn_lba_name[i];
		for (j = 0; pre[j]; j++) path[k++] = pre[j];
		for (j = 0; nm[j] && k < 38; j++) path[k++] = nm[j];
		path[k] = 0;
	}
	fd = sceIoOpen(path, 1, 0);
	if (fd < 0) { lg_hex("rg_open=", (unsigned int)fd); return 0; }
	ring_size_file = cn_lba_size[i];
	while (1) {
		unsigned int lim = ring_served + RING_SIZE - RING_CHUNK;
		unsigned int chunk, off;
		if (pos >= ring_size_file) break;
		if (pos >= lim) { sceKernelDelayThread(2000); continue; }
		chunk = ring_size_file - pos;
		if (chunk > RING_CHUNK) chunk = RING_CHUNK;
		if (pos + chunk > lim) chunk = lim - pos;
		off = pos % RING_SIZE;
		if (off + chunk > RING_SIZE) chunk = RING_SIZE - off;
		sceIoLseek(fd, (SceOff)pos, 0);
		n = sceIoRead(fd, ring_buf + off, (int)chunk);
		if (n <= 0) break;
		pos += (unsigned int)n;
		ring_written = pos;
	}
	sceIoClose(fd);
	lg_hex("rg_end=", pos);
	return 0;
}

static void ring_start(void)
{
	SceUID uid;
	unsigned int base;
	if (ring_started) return;
	ring_started = 1;
	uid = sceKernelAllocPartitionMemory(2, "p2ring", 0, RING_SIZE + 0x100, 0);
	if (uid < 0) { lg_hex("rg_alloc=", (unsigned int)uid); return; }
	base = (unsigned int)sceKernelGetBlockHeadAddr(uid);
	ring_buf = (unsigned char *)base;
	{
		SceUID th = sceKernelCreateThread("p2pref", ring_thread, 0x30, 0x4000, 0, 0);
		if (th >= 0) sceKernelStartThread(th, 0, 0);
		lg_hex("rg_th=", (unsigned int)th);
	}
	ring_ok = 1;
}

static int ring_available(unsigned int rel, unsigned int len)
{
	unsigned int end = rel + len;
	if (end < rel) return 0;
	if (end > ring_written) return 0;
	if (end > ring_size_file) return 0;
	if (ring_written > RING_SIZE && rel < ring_written - RING_SIZE) return 0;
	return 1;
}

static void ring_copy(unsigned char *dst, unsigned int rel, unsigned int len)
{
	unsigned int off = rel % RING_SIZE;
	unsigned int left = len;
	while (left) {
		unsigned int c = RING_SIZE - off;
		unsigned int q;
		if (c > left) c = left;
		for (q = 0; q < c; q++) dst[q] = ring_buf[off + q];
		dst += c;
		off = 0;
		left -= c;
	}
}
'''
marker = 'static int cn_umd_devctl('
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
# start ring at pspsys start
old0 = '''		if (base) {
			lg_hex("uhook=", (unsigned int)hook_umd_driver());'''
new0 = '''		if (base) {
			lg_hex("uhook=", (unsigned int)hook_umd_driver());
			ring_start();'''
assert old0 in src
src = src.replace(old0, new0, 1)
# serve from ring first
old = '''				if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);'''
new = '''				if (ring_ok && ring_available(rel, want)) {
					ring_copy((unsigned char *)outdata, rel, want);
					if (rel + want > ring_served) ring_served = rel + want;
				} else if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);
					if (rel + want > ring_served) ring_served = rel + want;'''
assert old in src, 'anchor2 not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v269.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v269 ok')
