# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 195);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v195 (stdio fopen hook -> ms0 movie) ===')
src = src.replace('#include "cn_legend_fix.h"',
                  '#include "cn_legend_fix.h"\n#include "cn_movie_open.h"')

helpers = r'''
/* ---- game fopen hook (v195) ---- */
extern void cn_fopen_pre(void);
extern void *fopen(const char *path, const char *mode);

static char cn_fbuf[72];
static volatile unsigned int cn_fcnt;
static volatile char cn_fpaths[16][48];

static const char *f_find(const char *h, const char *n)
{
	int i, j;
	for (i = 0; h[i]; i++) {
		for (j = 0; n[j]; j++) if (h[i + j] != n[j]) break;
		if (!n[j]) return h + i;
	}
	return 0;
}

static void f_record(const char *p)
{
	unsigned int n = cn_fcnt;
	int i;
	if (!p || n >= 16) return;
	for (i = 0; i < 47 && p[i]; i++) cn_fpaths[n][i] = p[i];
	cn_fpaths[n][i] = 0;
	cn_fcnt = n + 1;
}

void *cn_fopen_hook(const char *path, const char *mode)
{
	const char *p;
	int i, k;
	if (!path) return fopen(path, mode);
	f_record(path);
	p = f_find(path, "/movie/F0");
	if (p) {
		const char *pre = "ms0:/P2CN";
		for (k = 0; pre[k]; k++) cn_fbuf[k] = pre[k];
		for (i = 0; p[i]; i++) cn_fbuf[k + i] = p[i];
		cn_fbuf[k + i] = 0;
		return fopen(cn_fbuf, mode ? mode : "rb");
	}
	return fopen(path, mode);
}

static int hook_game_fopen(SceModule2 *m)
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
		if (k_streq((const char *)nm, "StdioForUser")) {
			unsigned int k;
			for (k = 0; k < n; k++) {
				unsigned int nid = *(volatile unsigned int *)(np + k * 4);
				if (nid == 0x172D316Eu) {
					unsigned int stub = sp2 + 8 * k + 4;
					unsigned int w = *(volatile unsigned int *)stub;
					lg_hex("f_stub=", stub);
					lg_hex("f_word=", w);
					lg_hex("f_paths=", (unsigned int)cn_fpaths);
					if ((w & 0x3Fu) != 0x0Cu) return -2;
					*(volatile unsigned int *)stub =
						0x08000000u | (((unsigned int)cn_fopen_pre >> 2) & 0x03FFFFFFu);
					sceKernelDcacheWritebackAll();
					sceKernelIcacheInvalidateAll();
					lg_s("f_hooked");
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
			lg_hex("fhook=", (unsigned int)hook_game_fopen(mod));
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v195.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v195 written ok')

imp = io.open(BASE + r'\imports_v70.S', encoding='utf-8').read()
imp = imp.rstrip() + '\n\n\tIMPORT_START "StdioForUser",0x00090000\n' \
      '\tIMPORT_FUNC  "StdioForUser",0x172D316E,fopen\n'
io.open(BASE + r'\imports_v195.S', 'w', encoding='utf-8', newline='\n').write(imp)
print('imports_v195.S written')
