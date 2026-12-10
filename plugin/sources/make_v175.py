# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 175);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v175 (kernel sceIoOpen hook) ===')
src = src.replace('#include "cn_legend_fix.h"',
                  '#include "cn_legend_fix.h"\n#include "cn_movie_open.h"')

helpers = r'''
/* ---- kernel-level movie open interception (v175) ---- */
extern void cn_kopen_hook(void);
extern unsigned int kopen_saved[2];
extern unsigned int kopen_after;
extern unsigned int kopen_tramp[8];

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
	static char buf[72];
	const char *p;
	int i, k;
	if (!path) return 0;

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

static int install_kopen_hook(void)
{
	extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);
	unsigned int fn = sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", 0x109F50BCu);
	lg_hex("kopen=", fn);
	if (!fn || fn < 0x88000000u || fn > 0x0A000000u) return -1;
	kopen_saved[0] = *(volatile unsigned int *)fn;
	kopen_saved[1] = *(volatile unsigned int *)(fn + 4);
	lg_hex("ksave0=", kopen_saved[0]);
	lg_hex("ksave1=", kopen_saved[1]);
	/* trampoline: saved instructions, then jump back to fn+8 */
	kopen_after = fn + 8u;
	kopen_tramp[0] = kopen_saved[0];
	kopen_tramp[1] = kopen_saved[1];
	kopen_tramp[2] = 0x08000000u | (((fn + 8u) >> 2) & 0x03FFFFFFu);
	kopen_tramp[3] = 0x00000000u;
	*(volatile unsigned int *)fn = 0x08000000u | (((unsigned int)cn_kopen_hook >> 2) & 0x03FFFFFFu);
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_hex("kopen_hooked=", fn);
	return 0;
}
'''

marker = 'int module_start(SceSize args, void *argp)'
assert marker in src
src = src.replace(marker, helpers + '\n' + marker, 1)

old = '''	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_s("handler set");'''
new = '''	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_s("handler set");
	lg_hex("kopenres=", (unsigned int)install_kopen_hook());'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v175.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v175 written ok')
