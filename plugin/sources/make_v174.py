# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 174);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v174 (movie open interception) ===')
src = src.replace('#include "cn_legend_fix.h"',
                  '#include "cn_legend_fix.h"\n#include "cn_movie_open.h"')

helpers = r'''
/* ---- movie open interception (v174) ---- */
extern void cnopen_hook(void);

static const char *m_find(const char *h, const char *n)
{
	int i, j;
	for (i = 0; h[i]; i++) {
		for (j = 0; n[j]; j++) if (h[i + j] != n[j]) break;
		if (!n[j]) return h + i;
	}
	return 0;
}

static int m_hex(int c)
{
	if (c >= '0' && c <= '9') return c - '0';
	if (c >= 'a' && c <= 'f') return c - 'a' + 10;
	if (c >= 'A' && c <= 'F') return c - 'A' + 10;
	return -1;
}

unsigned int cn_open_redirect(const char *path)
{
	static char buf[64];
	const char *p;
	int i, k;
	if (!path) return 0;

	/* LBA style: disc0:/sce_lbn0x..._size0x...  -> match by size */
	p = m_find(path, "_size0x");
	if (p) {
		unsigned int v = 0;
		int d;
		p += 7;
		while ((d = m_hex((unsigned char)*p)) >= 0) { v = (v << 4) | (unsigned int)d; p++; }
		for (i = 0; i < CN_MOVIE_N; i++) {
			if (cn_movie_size[i] == v) {
				const char *pre = "ms0:/P2CN/movie/";
				const char *nm = cn_movie_name[i];
				for (k = 0; pre[k]; k++) buf[k] = pre[k];
				for (i = 0; nm[i]; i++) buf[k + i] = nm[i];
				buf[k + i] = 0;
				return (unsigned int)buf;
			}
		}
	}
	/* normal style: .../movie/F0xxx.pmf */
	p = m_find(path, "/movie/F0");
	if (p) {
		const char *pre = "ms0:/P2CN";
		for (k = 0; pre[k]; k++) buf[k] = pre[k];
		for (i = 0; p[i]; i++) buf[k + i] = p[i];
		buf[k + i] = 0;
		return (unsigned int)buf;
	}
	return 0;
}

static int hook_io_open(SceModule2 *m)
{
	unsigned int top = m->stub_top, size = m->stub_size;
	unsigned int i, cnt;
	if (!top || size < 20) return -1;
	cnt = size / 20;
	lg_hex("stub_top=", top);
	lg_hex("stub_size=", size);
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
					unsigned int stub = sp2 + 16 * k;
					unsigned int w = *(volatile unsigned int *)stub;
					lg_hex("open_stub=", stub);
					lg_hex("open_word=", w);
					if (w == 0x03200008u) {
						*(volatile unsigned int *)stub =
							0x08000000u | (((unsigned int)cnopen_hook >> 2) & 0x03FFFFFFu);
						lg_s("open_hooked");
						return 0;
					}
					return -2;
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

old_call = '''		lg_hex("fmt=", (unsigned int)patch_path(mod));'''
new_call = '''		lg_hex("fmt=", (unsigned int)patch_path(mod));
		if (base) lg_hex("iohook=", (unsigned int)hook_io_open(mod));'''
assert old_call in src
src = src.replace(old_call, new_call, 1)
io.open(BASE + r'\main_v174.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v174 written ok')
