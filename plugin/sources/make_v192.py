# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 192);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v192 (sceIoRead hook, movie data substitution) ===')
src = src.replace('#include "cn_legend_fix.h"',
                  '#include "cn_legend_fix.h"\n#include "cn_movie_open.h"')

helpers = r'''
/* ---- game sceIoRead hook (v192) ---- */
extern void cn_read_pre(void);

#define CN_TBL 8
static int cn_fd[CN_TBL];
static int cn_idx[CN_TBL];
static unsigned int cn_cnt;

static int cn_match_size(unsigned int sz)
{
	int i;
	for (i = 0; i < CN_MOVIE_N; i++)
		if (cn_movie_size[i] == sz) return i;
	return -1;
}

static int cn_open_movie2(int idx)
{
	char path[40];
	const char *pre = "ms0:/P2CN/movie/";
	const char *nm = cn_movie_name[idx];
	int i, k = 0;
	for (i = 0; pre[i]; i++) path[k++] = pre[i];
	for (i = 0; nm[i]; i++) path[k++] = nm[i];
	path[k] = 0;
	return sceIoOpen(path, 1, 0);
}

static int cn_lookup(int fd)
{
	unsigned int i;
	for (i = 0; i < cn_cnt; i++) if (cn_fd[i] == fd) return cn_idx[i];
	return -2;
}

static int cn_register(int fd)
{
	unsigned int sz;
	SceOff save = sceIoLseek(fd, 0, 1 /* SEEK_CUR */);
	int idx;
	sceIoLseek(fd, 0, 2 /* SEEK_END */);
	sz = (unsigned int)sceIoLseek(fd, 0, 1);
	sceIoLseek(fd, save, 0);
	idx = cn_match_size(sz);
	if (idx >= 0 && cn_cnt < CN_TBL) {
		cn_fd[cn_cnt] = fd;
		cn_idx[cn_cnt] = idx;
		cn_cnt++;
		return idx;
	}
	if (cn_cnt < CN_TBL) {
		cn_fd[cn_cnt] = fd;
		cn_idx[cn_cnt] = -1;
		cn_cnt++;
	}
	return -1;
}

int cn_read_hook(int fd, void *buf, int size)
{
	int idx = cn_lookup(fd);
	int ret;
	if (idx == -2) idx = cn_register(fd);
	if (idx >= 0 && idx != -1) {
		SceOff pos = sceIoLseek(fd, 0, 1);
		ret = sceIoRead(fd, buf, size);
		if (ret > 0) {
			int mf = cn_open_movie2(idx);
			if (mf >= 0) {
				int got = sceIoRead(mf, buf, ret);
				sceIoClose(mf);
				if (got > 0) return got;
			}
		}
		return ret;
	}
	return sceIoRead(fd, buf, size);
}

static int hook_game_read(SceModule2 *m)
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
				if (nid == 0x6A638D83u) {
					unsigned int stub = sp2 + 8 * k - 4;
					unsigned int w = *(volatile unsigned int *)stub;
					lg_hex("r_stub=", stub);
					lg_hex("r_word=", w);
					if ((w & 0x3Fu) != 0x0Cu) return -2;
					*(volatile unsigned int *)stub =
						0x08000000u | (((unsigned int)cn_read_pre >> 2) & 0x03FFFFFFu);
					sceKernelDcacheWritebackAll();
					sceKernelIcacheInvalidateAll();
					lg_s("r_hooked");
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
			lg_hex("rhook=", (unsigned int)hook_game_read(mod));
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v192.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v192 written ok')
