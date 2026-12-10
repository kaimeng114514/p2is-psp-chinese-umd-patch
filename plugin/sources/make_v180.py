# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'

src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 180);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v180 (umd driver probe) ===')

helpers = r'''
/* ---- UMD driver probe (v180) ---- */
extern PspIoDrv *sctrlHENFindDriver(const char *drvname);

static void probe_umd_driver(void)
{
	PspIoDrv *drv = sctrlHENFindDriver("umd");
	lg_hex("umddrv=", (unsigned int)drv);
	if (drv) {
		unsigned int f = (unsigned int)drv->funcs;
		lg_hex("umdfuncs=", f);
		if (f) {
			lg_hex("umd_f0=", *(volatile unsigned int *)(f + 0));
			lg_hex("umd_f1=", *(volatile unsigned int *)(f + 4));
			lg_hex("umd_f2=", *(volatile unsigned int *)(f + 8));
			lg_hex("umd_f3=", *(volatile unsigned int *)(f + 12));
			lg_hex("umd_ioRead=", *(volatile unsigned int *)(f + 16));
			lg_hex("umd_devctl=", *(volatile unsigned int *)(f + 4 * 20));
			lg_hex("umd_devctl2=", *(volatile unsigned int *)(f + 4 * 19));
			lg_hex("umd_devctl3=", *(volatile unsigned int *)(f + 4 * 21));
		}
	}
}
'''

marker = 'static int on_module_start(SceModule2 *mod)'
assert marker in src
src = src.replace(marker, helpers + '\n' + marker, 1)

old = '''		if (base) {
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
new = '''		if (base) {
			probe_umd_driver();
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v180.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v180 written ok')

# imports with sctrlHENFindDriver
imp = io.open(BASE + r'\imports_v132.S', encoding='utf-8').read()
if 'sctrlHENFindDriver' not in imp:
    imp = imp.replace('\tIMPORT_FUNC  "SystemCtrlForKernel",0x5E2D50F9,sctrlHENFindFunction',
                      '\tIMPORT_FUNC  "SystemCtrlForKernel",0x5E2D50F9,sctrlHENFindFunction\n'
                      '\tIMPORT_FUNC  "SystemCtrlForKernel",0xB27DB908,sctrlHENFindDriver')
io.open(BASE + r'\imports_v180.S', 'w', encoding='utf-8', newline='\n').write(imp)
print('imports_v180.S written')
