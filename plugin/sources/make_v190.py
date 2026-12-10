# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 190);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v190 (openAsync hook -> ms0 movie) ===')
src = src.replace('#include "cn_legend_fix.h"',
                  '#include "cn_legend_fix.h"\n#include "cn_movie_open.h"')

helpers = r'''
/* ---- game openAsync hook (v190) ---- */
extern void cn_open_pre(void);
extern int sceIoOpenAsync(const char *file, int flags, int mode);

static char cn_open_buf[72];
static volatile unsigned int cn_open_cnt;
static volatile char cn_open_paths[16][40];

static const char *m_find2(const char *h, const char *n)
{
	int i, j;
	for (i = 0; h[i]; i++) {
		for (j = 0; n[j]; j++) if (h[i + j] != n[j]) break;
		if (!n[j]) return h + i;
	}
	return 0;
}

static int m_hex2(int c)
{
	if (c >= '0' && c <= '9') return c - '0';
	if (c >= 'a' && c <= 'f') return c - 'a' + 10;
	if (c >= 'A' && c <= 'F') return c - 'A' + 10;
	return -1;
}

static void cn_record(const char *p)
{
	unsigned int n = cn_open_cnt;
	int i;
	if (n >= 16) return;
	for (i = 0; i < 39 && p[i]; i++) cn_open_paths[n][i] = p[i];
	cn_open_paths[n][i] = 0;
	cn_open_cnt = n + 1;
}

int cn_open_hook2(const char *path, int flags, int mode)
{
	const char *p;
	int i, k;
	if (!path) return sceIoOpenAsync(path, flags, mode);
	cn_record(path);

	p = m_find2(path, "_size0x");
	if (p) {
		unsigned int v = 0;
		int d;
		p += 7;
		while ((d = m_hex2((unsigned char)*p)) >= 0) { v = (v << 4) | (unsigned int)d; p++; }
		for (i = 0; i < CN_MOVIE_N; i++) {
			if (cn_movie_size[i] == v) {
				const char *pre = "ms0:/P2CN/movie/";
				const char *nm = cn_movie_name[i];
				for (k = 0; pre[k]; k++) cn_open_buf[k] = pre[k];
				for (i = 0; nm[i]; i++) cn_open_buf[k + i] = nm[i];
				cn_open_buf[k + i] = 0;
				return sceIoOpenAsync(cn_open_buf, flags, mode);
			}
		}
	}
	p = m_find2(path, "/movie/F0");
	if (p) {
		const char *pre = "ms0:/P2CN";
		for (k = 0; pre[k]; k++) cn_open_buf[k] = pre[k];
		for (i = 0; p[i]; i++) cn_open_buf[k + i] = p[i];
		cn_open_buf[k + i] = 0;
		return sceIoOpenAsync(cn_open_buf, flags, mode);
	}
	return sceIoOpenAsync(path, flags, mode);
}

static int hook_game_open(SceModule2 *m)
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
				if (nid == 0x63632449u) {
					unsigned int stub = sp2 + 8 * k - 4;
					unsigned int w = *(volatile unsigned int *)stub;
					lg_hex("o_stub=", stub);
					lg_hex("o_word=", w);
					lg_hex("o_buf=", (unsigned int)cn_open_buf);
					lg_hex("o_paths=", (unsigned int)cn_open_paths);
					if ((w & 0x3Fu) != 0x0Cu) return -2;
					*(volatile unsigned int *)stub =
						0x08000000u | (((unsigned int)cn_open_pre >> 2) & 0x03FFFFFFu);
					sceKernelDcacheWritebackAll();
					sceKernelIcacheInvalidateAll();
					lg_s("o_hooked");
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
			lg_hex("ohook=", (unsigned int)hook_game_open(mod));
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v190.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v190 written ok')

imp = io.open(BASE + r'\imports_v188.S', encoding='utf-8').read()
if 'sceIoOpenAsync' not in imp:
    imp = imp.replace('\tIMPORT_FUNC  "IoFileMgrForUser",0x54F5FB11,sceIoDevctl',
                      '\tIMPORT_FUNC  "IoFileMgrForUser",0x54F5FB11,sceIoDevctl\n'
                      '\tIMPORT_FUNC  "IoFileMgrForUser",0x63632449,sceIoOpenAsync')
io.open(BASE + r'\imports_v190.S', 'w', encoding='utf-8', newline='\n').write(imp)
print('imports_v190.S written')
