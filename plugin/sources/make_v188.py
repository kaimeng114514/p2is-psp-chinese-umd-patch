# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 188);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v188 (devctl hook via plugin import) ===')
src = src.replace('#include "cn_legend_fix.h"',
                  '#include "cn_legend_fix.h"\n#include "cn_movie_lba.h"\n#include "cn_movie_open.h"')

helpers = r'''
/* ---- game devctl hook via plugin's own import (v188) ---- */
extern void cn_dc_pre(void);

static int dc_movie_fd = -1;
static int dc_movie_idx = -1;
static volatile unsigned int dc_count2;
static volatile unsigned int dc_rec2[64 * 4];

#define DC_READ_GENERAL 0x01E380C0u
#define DC_READ_SECTORS 0x01F200A1u
#define DC_READ_CACHE   0x01F200A2u

static unsigned int dc_offset(unsigned int indata)
{
	volatile int *p = (volatile int *)indata;
	int lba_top = p[2], bs_total = p[4], bs_centre = p[5], bs_start = p[6], bs_last = p[7];
	(void)bs_total;
	if (!bs_start) return (unsigned int)lba_top * 2048u;
	if (bs_centre) return (unsigned int)lba_top * 2048u - (unsigned int)bs_start + 2048u;
	if (!bs_last) return (unsigned int)lba_top * 2048u + (unsigned int)bs_start;
	return (unsigned int)lba_top * 2048u - (unsigned int)bs_start + 2048u;
}

static int dc_open_movie(int idx)
{
	char path[40];
	const char *pre = "ms0:/P2CN/movie/";
	const char *nm = cn_lba_name[idx];
	int i, k = 0;
	for (i = 0; pre[i]; i++) path[k++] = pre[i];
	for (i = 0; nm[i]; i++) path[k++] = nm[i];
	path[k] = 0;
	return sceIoOpen(path, 1 /* PSP_O_RDONLY */, 0);
}

int cn_dc_hook(int fd, unsigned int cmd, void *indata, int inlen, void *outdata, int outlen)
{
	int ret = sceIoDevctl(fd, cmd, indata, inlen, outdata, outlen);
	unsigned int n = dc_count2;
	if (n < 64) {
		dc_rec2[n * 4 + 0] = cmd;
		dc_rec2[n * 4 + 1] = (unsigned int)indata;
		dc_rec2[n * 4 + 2] = (unsigned int)inlen;
		dc_rec2[n * 4 + 3] = (unsigned int)outlen;
		dc_count2 = n + 1;
	}
	if ((cmd == DC_READ_GENERAL || cmd == DC_READ_SECTORS || cmd == DC_READ_CACHE) &&
	    indata && outdata && outlen > 0) {
		unsigned int off = dc_offset((unsigned int)indata);
		int i;
		for (i = 0; i < CN_MOVIE_LBA_N; i++) {
			unsigned int start = cn_lba_top[i] * 2048u;
			unsigned int end = start + cn_lba_size[i];
			if (off >= start && off < end) {
				unsigned int rel = off - start;
				unsigned int want = (unsigned int)outlen;
				if (rel + want > cn_lba_size[i]) want = cn_lba_size[i] - rel;
				if (dc_movie_idx != i || dc_movie_fd < 0) {
					if (dc_movie_fd >= 0) sceIoClose(dc_movie_fd);
					dc_movie_fd = dc_open_movie(i);
					dc_movie_idx = i;
				}
				if (dc_movie_fd >= 0) {
					int got;
					sceIoLseek(dc_movie_fd, (long long)rel, 0 /* SEEK_SET */);
					got = sceIoRead(dc_movie_fd, outdata, (int)want);
					if (got > 0) ret = got;
				}
				break;
			}
		}
	}
	return ret;
}

static int hook_game_devctl2(SceModule2 *m)
{
	unsigned int top = m->stub_top, size = m->stub_size;
	unsigned int i, cnt;
	if (!top || size < 20) return -1;
	cnt = size / 20;
	for (i = 0; i < cnt; i++) {
		unsigned int e = top + i * 20;
		unsigned int nm = *(volatile unsigned int *)(e + 0);
		unsigned int n  = *(volatile unsigned short *)(e + 8);
		unsigned int np = *(volatile unsigned int *)(e + 12);
		unsigned int sp2 = *(volatile unsigned int *)(e + 16);
		if (!nm || !n || !np || !sp2) continue;
		if (k_streq((const char *)nm, "IoFileMgrForUser")) {
			unsigned int k;
			for (k = 0; k < n; k++) {
				unsigned int nid = *(volatile unsigned int *)(np + k * 4);
				if (nid == 0x54F5FB11u) {
					unsigned int stub = sp2 + 8 * k + 4;
					unsigned int w = *(volatile unsigned int *)stub;
					lg_hex("d8_stub=", stub);
					lg_hex("d8_word=", w);
					lg_hex("d8_rec=", (unsigned int)dc_rec2);
					if ((w & 0x3Fu) != 0x0Cu) return -2;
					*(volatile unsigned int *)stub =
						0x08000000u | (((unsigned int)cn_dc_pre >> 2) & 0x03FFFFFFu);
					sceKernelDcacheWritebackAll();
					sceKernelIcacheInvalidateAll();
					lg_s("d8_hooked");
					return 0;
				}
			}
			return -3;
		}
	}
	return -4;
}
'''
marker = 'static int on_module_start(SceModule2 *mod)'
assert marker in src
src = src.replace(marker, helpers + '\n' + marker, 1)
old = '''		if (base) {
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
new = '''		if (base) {
			lg_hex("d8hook=", (unsigned int)hook_game_devctl2(mod));
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v188.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v188 written ok')

imp = io.open(BASE + r'\imports_v70.S', encoding='utf-8').read()
imp = imp.replace('\tIMPORT_FUNC  "IoFileMgrForKernel",0x810C4BC3,sceIoClose',
                  '\tIMPORT_FUNC  "IoFileMgrForKernel",0x810C4BC3,sceIoClose\n'
                  '\tIMPORT_FUNC  "IoFileMgrForKernel",0x6A638D83,sceIoRead\n'
                  '\tIMPORT_FUNC  "IoFileMgrForKernel",0x27EB27B8,sceIoLseek')
imp = imp.rstrip() + '\n\n\tIMPORT_START "IoFileMgrForUser",0x00090000\n' \
      '\tIMPORT_FUNC  "IoFileMgrForUser",0x54F5FB11,sceIoDevctl\n'
io.open(BASE + r'\imports_v188.S', 'w', encoding='utf-8', newline='\n').write(imp)
print('imports_v188.S written')
