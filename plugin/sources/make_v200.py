# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 200);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v200 (correct sctrl NIDs probe) ===')

helpers = r'''
/* ---- correct-NID probe (v200) ---- */
extern unsigned int sctrlHENFindDriver(const char *drv);
extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);

static void probe_sctrl(void)
{
	unsigned int d = sctrlHENFindDriver("umd");
	unsigned int f = sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", 0x109F50BCu);
	lg_hex("p_drv_umd=", d);
	lg_hex("p_fn_open=", f);
	if (d) {
		lg_hex("p_drv_name=", *(volatile unsigned int *)d);
		lg_hex("p_drv_funcs=", *(volatile unsigned int *)(d + 12));
	}
}
'''
marker = 'static int on_module_start(SceModule2 *mod)'
assert marker in src
src = src.replace(marker, helpers + '\n' + marker, 1)
old = '''		if (base) {
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
new = '''		if (base) {
			probe_sctrl();
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v200.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v200 written ok')
