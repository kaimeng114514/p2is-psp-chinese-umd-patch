# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 182);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v182 (Kernel_Library module lookup probe) ===')

helpers = r'''
/* ---- find sceIOFileManager module (v182) ---- */

static int in_kernel(unsigned int p)
{
	return (p >= 0x88000000u && p < 0x8A000000u) || (p >= 0x08000000u && p < 0x0A000000u);
}

static void probe_ioman(void)
{
	SceModule2 *m = (SceModule2 *)sceKernelFindModuleByName("sceIOFileManager");
	lg_hex("ioman_p=", (unsigned int)m);
	if (m && in_kernel((unsigned int)m)) {
		lg_hex("ioman_text=", m->text_addr);
		lg_hex("ioman_textsz=", m->text_size);
		lg_hex("ioman_data=", m->data_size);
		lg_hex("ioman_bss=", m->bss_size);
		lg_hex("ioman_seg0=", m->segmentaddr[0]);
		lg_hex("ioman_seg0s=", m->segmentsize[0]);
		lg_hex("ioman_seg1=", m->segmentaddr[1]);
		lg_hex("ioman_seg1s=", m->segmentsize[1]);
	}
}
'''
marker = 'static int on_module_start(SceModule2 *mod)'
assert marker in src
src = src.replace(marker, helpers + '\n' + marker, 1)
old = '''		if (base) {
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
new = '''		if (base) {
			probe_ioman();
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v182.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v182 written ok')

# imports: add sceKernelFindModuleByName (Kernel_Library 0x044ACA56)
imp = io.open(BASE + r'\imports_v70.S', encoding='utf-8').read()
if 'sceKernelFindModuleByName' not in imp:
    imp = imp.rstrip() + '\n\n\tIMPORT_START "Kernel_Library",0x00090000\n' \
          '\tIMPORT_FUNC  "Kernel_Library",0x044ACA56,sceKernelFindModuleByName\n'
io.open(BASE + r'\imports_v182.S', 'w', encoding='utf-8', newline='\n').write(imp)
print('imports_v182.S written')
