# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 183);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v183 (K1=0 kernel lookups) ===')

helpers = r'''
/* ---- kernel lookups with K1 = 0 (v183) ---- */
extern unsigned int pspSdkSetK1(unsigned int k1);
extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);

static int in_kernel(unsigned int p)
{
	return (p >= 0x88000000u && p < 0x8A000000u) || (p >= 0x08000000u && p < 0x0A000000u);
}

static void probe_ioman(void)
{
	unsigned int k1 = pspSdkSetK1(0);
	SceModule2 *m = (SceModule2 *)sceKernelFindModuleByName("sceIOFileManager");
	unsigned int f = sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", 0x109F50BCu);
	pspSdkSetK1(k1);

	lg_hex("ioman_p=", (unsigned int)m);
	lg_hex("kfind_open=", f);
	if (m && in_kernel((unsigned int)m)) {
		lg_hex("ioman_text=", m->text_addr);
		lg_hex("ioman_textsz=", m->text_size);
		lg_hex("ioman_data=", m->data_size);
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
io.open(BASE + r'\main_v183.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v183 written ok')

imp = io.open(BASE + r'\imports_v132.S', encoding='utf-8').read()
if 'pspSdkSetK1' not in imp:
    imp = imp.replace('\tIMPORT_START "UtilsForKernel",0x00090000',
                      '\tIMPORT_START "Kernel_Library",0x00090000\n'
                      '\tIMPORT_FUNC  "Kernel_Library",0x092968F4,pspSdkSetK1\n'
                      '\tIMPORT_FUNC  "Kernel_Library",0x044ACA56,sceKernelFindModuleByName\n\n'
                      '\tIMPORT_START "UtilsForKernel",0x00090000', 1)
io.open(BASE + r'\imports_v183.S', 'w', encoding='utf-8', newline='\n').write(imp)
print('imports_v183.S written')
