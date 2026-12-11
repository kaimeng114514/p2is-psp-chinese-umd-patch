# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v206.c', encoding='utf-8').read()
src = src.replace('1, 206', '1, 219').replace('v206 (sub fix: return bytes read)',
                                               'v219 (+ isofs driver hook for gallery)')
src = src.replace('#include "cn_movie_open.h"',
                  '#include "cn_movie_open.h"\n#include "cn_movie_lba.h"')

helpers = r'''
/* ---- isofs driver hook: gallery movie playback (v219) ---- */
#include <pspiofilemgr_kernel.h>

extern unsigned int sctrlHENFindDriver(const char *drvname);

typedef int (*iso_open_fn)(PspIoDrvFileArg *, char *, int, SceMode);
typedef int (*iso_read_fn)(PspIoDrvFileArg *, char *, int);
typedef int (*iso_close_fn)(PspIoDrvFileArg *);
typedef SceOff (*iso_lseek_fn)(PspIoDrvFileArg *, SceOff, int);

static iso_open_fn iso_open0;
static iso_read_fn iso_read0;
static iso_close_fn iso_close0;
static iso_lseek_fn iso_lseek0;

#define ISO_TBL 16
static PspIoDrvFileArg *iso_arg[ISO_TBL];
static int iso_idx[ISO_TBL];
static int iso_fd[ISO_TBL];
static unsigned int iso_off[ISO_TBL];
static int iso_n;

static int iso_find(PspIoDrvFileArg *a)
{
	int i;
	for (i = 0; i < iso_n; i++) if (iso_arg[i] == a) return i;
	return -1;
}

static int iso_name_idx(const char *file)
{
	int i;
	if (!file) return -1;
	for (i = 0; i < CN_MOVIE_LBA_N; i++) {
		const char *h = file;
		const char *n = cn_lba_name[i];
		int k;
		while (*h) {
			for (k = 0; n[k]; k++) if (h[k] != n[k]) break;
			if (!n[k]) return i;
			h++;
		}
	}
	return -1;
}

static int iso_open_movie(int idx)
{
	char path[40];
	const char *pre = "ms0:/P2CN/movie/";
	const char *nm = cn_lba_name[idx];
	int i, k = 0;
	for (i = 0; pre[i]; i++) path[k++] = pre[i];
	for (i = 0; nm[i]; i++) path[k++] = nm[i];
	path[k] = 0;
	return sceIoOpen(path, 1, 0);
}

static int cn_iso_open(PspIoDrvFileArg *arg, char *file, int flags, SceMode mode)
{
	int r = iso_open0(arg, file, flags, mode);
	int idx;
	if (r >= 0) {
		idx = iso_name_idx(file);
		if (idx >= 0 && iso_n < ISO_TBL) {
			iso_arg[iso_n] = arg;
			iso_idx[iso_n] = idx;
			iso_fd[iso_n] = iso_open_movie(idx);
			iso_off[iso_n] = 0;
			iso_n++;
			lg_hex("g_open=", (unsigned int)arg);
			lg_hex("g_idx=", (unsigned int)idx);
			lg_hex("g_fd=", (unsigned int)iso_fd[iso_n - 1]);
		}
	}
	return r;
}

static int cn_iso_read(PspIoDrvFileArg *arg, char *data, int len)
{
	int k = iso_find(arg);
	if (k >= 0 && iso_fd[k] >= 0) {
		int r = iso_read0(arg, data, len);
		if (r > 0) {
			int got;
			sceIoLseek(iso_fd[k], (SceOff)iso_off[k], 0);
			got = sceIoRead(iso_fd[k], data, r);
			iso_off[k] += r;
			if (got > 0 && got < r) {
				/* short read: keep rest of disc data */
			}
		}
		return r;
	}
	return iso_read0(arg, data, len);
}

static int cn_iso_close(PspIoDrvFileArg *arg)
{
	int k = iso_find(arg);
	if (k >= 0) {
		if (iso_fd[k] >= 0) sceIoClose(iso_fd[k]);
		iso_arg[k] = iso_arg[iso_n - 1];
		iso_idx[k] = iso_idx[iso_n - 1];
		iso_fd[k] = iso_fd[iso_n - 1];
		iso_off[k] = iso_off[iso_n - 1];
		iso_n--;
	}
	return iso_close0(arg);
}

static SceOff cn_iso_lseek(PspIoDrvFileArg *arg, SceOff ofs, int whence)
{
	SceOff r = iso_lseek0(arg, ofs, whence);
	int k = iso_find(arg);
	if (k >= 0 && r >= 0) iso_off[k] = (unsigned int)r;
	return r;
}

static int hook_isofs(void)
{
	PspIoDrv *drv = (PspIoDrv *)sctrlHENFindDriver("isofs");
	lg_hex("g_drv=", (unsigned int)drv);
	if (!drv || !drv->funcs) return -1;
	iso_open0 = drv->funcs->IoOpen;
	iso_read0 = drv->funcs->IoRead;
	iso_close0 = drv->funcs->IoClose;
	iso_lseek0 = drv->funcs->IoLseek;
	lg_hex("g_open0=", (unsigned int)iso_open0);
	lg_hex("g_read0=", (unsigned int)iso_read0);
	if (!iso_open0 || !iso_read0) return -2;
	drv->funcs->IoOpen = cn_iso_open;
	drv->funcs->IoRead = cn_iso_read;
	drv->funcs->IoClose = cn_iso_close;
	if (iso_lseek0) drv->funcs->IoLseek = cn_iso_lseek;
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_s("g_hooked");
	return 0;
}
'''
marker = 'static int on_module_start(SceModule2 *mod)'
assert marker in src
src = src.replace(marker, helpers + '\n' + marker, 1)
old = '''		if (base) {
			lg_hex("uhook=", (unsigned int)hook_umd_driver());'''
new = '''		if (base) {
			lg_hex("ghook=", (unsigned int)hook_isofs());
			lg_hex("uhook=", (unsigned int)hook_umd_driver());'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v219.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v219 ok')
