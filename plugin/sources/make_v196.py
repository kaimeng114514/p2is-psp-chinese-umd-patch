# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 196);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v196 (toggling devctl hook + movie substitution) ===')
src = src.replace('#include "cn_legend_fix.h"',
                  '#include "cn_legend_fix.h"\n#include "cn_movie_lba.h"\n#include "cn_movie_open.h"')

helpers = r'''
/* ---- toggling devctl hook (v196) ---- */
extern void cn_dev_pre(void);
extern void cn_dev_post(void);

static unsigned int dc_stub;
static unsigned int dc_orig;
static unsigned int dc_jpre;
static unsigned int dc_jpost;
static volatile unsigned int dc_args[6];
static volatile unsigned int dc_n;
static volatile unsigned int dc_rec[32 * 6];
static int dc_fd = -1, dc_fi = -1;

unsigned int cn_pre_setup(unsigned int fd, unsigned int cmd, unsigned int indata,
                          unsigned int inlen, unsigned int outdata, unsigned int outlen)
{
	dc_args[0] = fd; dc_args[1] = cmd; dc_args[2] = indata;
	dc_args[3] = inlen; dc_args[4] = outdata; dc_args[5] = outlen;
	*(volatile unsigned int *)dc_stub = dc_orig;
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	return dc_stub;
}

static unsigned int lba_off(unsigned int indata)
{
	volatile int *p = (volatile int *)indata;
	int top = p[2], ctr = p[5], st = p[6], lst = p[7];
	if (!st) return (unsigned int)top * 2048u;
	if (ctr) return (unsigned int)top * 2048u - (unsigned int)st + 2048u;
	if (!lst) return (unsigned int)top * 2048u + (unsigned int)st;
	return (unsigned int)top * 2048u - (unsigned int)st + 2048u;
}

int cn_post_exec(int ret)
{
	unsigned int cmd = dc_args[1], indata = dc_args[2];
	unsigned int outdata = dc_args[4], outlen = dc_args[5];
	unsigned int n = dc_n;
	if (n < 32) {
		dc_rec[n * 6 + 0] = cmd;
		dc_rec[n * 6 + 1] = indata;
		dc_rec[n * 6 + 2] = outdata;
		dc_rec[n * 6 + 3] = outlen;
		dc_rec[n * 6 + 4] = (unsigned int)ret;
		dc_rec[n * 6 + 5] = indata ? lba_off(indata) : 0;
		dc_n = n + 1;
	}
	if (ret > 0 && indata && outdata && outlen > 0 &&
	    (cmd == 0x01E380C0u || cmd == 0x01F200A1u || cmd == 0x01F200A2u)) {
		unsigned int off = lba_off(indata);
		int i;
		for (i = 0; i < CN_MOVIE_LBA_N; i++) {
			unsigned int s = cn_lba_top[i] * 2048u;
			unsigned int e = s + cn_lba_size[i];
			if (off >= s && off < e) {
				unsigned int rel = off - s, want = outlen;
				if (rel + want > cn_lba_size[i]) want = cn_lba_size[i] - rel;
				if (dc_fi != i || dc_fd < 0) {
					char path[40];
					const char *pre = "ms0:/P2CN/movie/";
					const char *nm = cn_lba_name[i];
					int k = 0, j;
					for (j = 0; pre[j]; j++) path[k++] = pre[j];
					for (j = 0; nm[j]; j++) path[k++] = nm[j];
					path[k] = 0;
					if (dc_fd >= 0) sceIoClose(dc_fd);
					dc_fd = sceIoOpen(path, 1, 0);
					dc_fi = i;
				}
				if (dc_fd >= 0) {
					int got;
					sceIoLseek(dc_fd, (SceOff)rel, 0);
					got = sceIoRead(dc_fd, (void *)outdata, (int)want);
					if (got > 0) ret = got;
				}
				break;
			}
		}
	}
	*(volatile unsigned int *)dc_stub = dc_jpre;
	sceKernelIcacheInvalidateAll();
	return ret;
}

static int hook_game_devctl3(SceModule2 *m)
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
					dc_stub = sp2 + 8 * k + 4;
					dc_orig = *(volatile unsigned int *)dc_stub;
					lg_hex("t_stub=", dc_stub);
					lg_hex("t_word=", dc_orig);
					lg_hex("t_rec=", (unsigned int)dc_rec);
					if ((dc_orig & 0x3Fu) != 0x0Cu) return -2;
					dc_jpre = 0x08000000u | (((unsigned int)cn_dev_pre >> 2) & 0x03FFFFFFu);
					dc_jpost = 0x08000000u | (((unsigned int)cn_dev_post >> 2) & 0x03FFFFFFu);
					*(volatile unsigned int *)dc_stub = dc_jpre;
					*(volatile unsigned int *)(dc_stub + 4) = dc_jpost;
					sceKernelDcacheWritebackAll();
					sceKernelIcacheInvalidateAll();
					lg_s("t_hooked");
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
			lg_hex("thook=", (unsigned int)hook_game_devctl3(mod));
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v196.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v196 written ok')
