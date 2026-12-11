# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 218);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v218 (driver probe) ===')

helpers = r'''
/* ---- driver probe (v218) ---- */
extern unsigned int sctrlHENFindDriver(const char *drvname);

static void probe_drivers(void)
{
	static const char *names[] = { "umd", "disc0", "isofs", "umd9660", "lcd", "ms0", "fatms0", "host0" };
	int i;
	for (i = 0; i < 8; i++) {
		unsigned int d = sctrlHENFindDriver(names[i]);
		lg_hex("drv=", d);
		if (d) {
			unsigned int f = *(volatile unsigned int *)(d + 16);
			lg_hex("drv_funcs=", f);
			if (f) {
				lg_hex("drv_open=", *(volatile unsigned int *)(f + 8));
				lg_hex("drv_read=", *(volatile unsigned int *)(f + 16));
				lg_hex("drv_devctl=", *(volatile unsigned int *)(f + 80));
			}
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
			probe_drivers();
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v218.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v218 ok')
