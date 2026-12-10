# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 201);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v201 (umd driver IoDevctl hook -> ms0 movies) ===')
src = src.replace('#include "cn_legend_fix.h"',
                  '#include "cn_legend_fix.h"\n#include "cn_movie_lba.h"')

helpers = r'''
/* ---- umd driver IoDevctl hook (v201) ---- */
#include <pspiofilemgr_kernel.h>

extern unsigned int sctrlHENFindDriver(const char *drv);
extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);

typedef int (*dc_fn)(PspIoDrvFileArg *, const char *, unsigned int, void *, int, void *, int);

static dc_fn d_orig;
static volatile unsigned int d_cnt;
static volatile unsigned int d_rec[32 * 5];
static int d_fd = -1, d_fi = -1;

static unsigned int d_offset(unsigned int indata)
{
	volatile int *p = (volatile int *)indata;
	int top = p[2], ctr = p[5], st = p[6], lst = p[7];
	if (!st) return (unsigned int)top * 2048u;
	if (ctr) return (unsigned int)top * 2048u - (unsigned int)st + 2048u;
	if (!lst) return (unsigned int)top * 2048u + (unsigned int)st;
	return (unsigned int)top * 2048u - (unsigned int)st + 2048u;
}

static int cn_umd_devctl(PspIoDrvFileArg *arg, const char *devname, unsigned int cmd,
                         void *indata, int inlen, void *outdata, int outlen)
{
	int ret;
	unsigned int n;
	if (!d_orig) return -1;
	ret = d_orig(arg, devname, cmd, indata, inlen, outdata, outlen);
	n = d_cnt;
	if (n < 32) {
		d_rec[n * 5 + 0] = cmd;
		d_rec[n * 5 + 1] = (unsigned int)indata;
		d_rec[n * 5 + 2] = (unsigned int)outdata;
		d_rec[n * 5 + 3] = (unsigned int)outlen;
		d_rec[n * 5 + 4] = indata ? d_offset((unsigned int)indata) : 0;
		d_cnt = n + 1;
	}
	if (ret > 0 && indata && outdata && outlen > 0 &&
	    (cmd == 0x01E380C0u || cmd == 0x01F200A1u || cmd == 0x01F200A2u)) {
		unsigned int off = d_offset((unsigned int)indata);
		int i;
		for (i = 0; i < CN_MOVIE_LBA_N; i++) {
			unsigned int s = cn_lba_top[i] * 2048u;
			unsigned int e = s + cn_lba_size[i];
			if (off >= s && off < e) {
				unsigned int rel = off - s, want = (unsigned int)outlen;
				if (rel + want > cn_lba_size[i]) want = cn_lba_size[i] - rel;
				if (d_fi != i || d_fd < 0) {
					char path[40];
					const char *pre = "ms0:/P2CN/movie/";
					const char *nm = cn_lba_name[i];
					int k = 0, j;
					for (j = 0; pre[j]; j++) path[k++] = pre[j];
					for (j = 0; nm[j]; j++) path[k++] = nm[j];
					path[k] = 0;
					if (d_fd >= 0) sceIoClose(d_fd);
					d_fd = sceIoOpen(path, 1, 0);
					d_fi = i;
				}
				if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);
					if (got > 0) ret = got;
				}
				break;
			}
		}
	}
	return ret;
}

static int hook_umd_driver(void)
{
	PspIoDrv *drv = (PspIoDrv *)sctrlHENFindDriver("umd");
	lg_hex("u_drv=", (unsigned int)drv);
	if (!drv || !drv->funcs) return -1;
	lg_hex("u_devctl=", (unsigned int)drv->funcs->IoDevctl);
	lg_hex("u_rec=", (unsigned int)d_rec);
	if (!drv->funcs->IoDevctl) return -2;
	d_orig = drv->funcs->IoDevctl;
	drv->funcs->IoDevctl = cn_umd_devctl;
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_s("u_hooked");
	return 0;
}
'''
marker = 'static int on_module_start(SceModule2 *mod)'
assert marker in src
src = src.replace(marker, helpers + '\n' + marker, 1)
old = '''		if (base) {
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
new = '''		if (base) {
			lg_hex("uhook=", (unsigned int)hook_umd_driver());
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v201.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v201 written ok')
