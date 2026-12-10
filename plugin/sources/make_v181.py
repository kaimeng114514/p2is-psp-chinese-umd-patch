# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 181);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v181 (find driver pointer only) ===')

helpers = r'''
/* ---- UMD driver probe (v181, pointer only) ---- */
extern unsigned int sctrlHENFindDriver(const char *drvname);
static void probe_umd_ptr(void)
{
	unsigned int d = sctrlHENFindDriver("umd");
	lg_hex("umddrv_p=", d);
}
'''
marker = 'static int on_module_start(SceModule2 *mod)'
assert marker in src
src = src.replace(marker, helpers + '\n' + marker, 1)
old = '''		if (base) {
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
new = '''		if (base) {
			probe_umd_ptr();
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v181.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v181 written ok')
