# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 186);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v186 (read-only stub table dump) ===')

helpers = r'''
/* ---- read-only stub table inspection (v186) ---- */
static void dump_io_stubs(SceModule2 *m)
{
	unsigned int top = m->stub_top, size = m->stub_size;
	unsigned int i, cnt;
	if (!top || size < 20) { lg_hex("st_top=", top); return; }
	cnt = size / 20;
	lg_hex("st_top=", top);
	lg_hex("st_cnt=", cnt);
	for (i = 0; i < cnt; i++) {
		unsigned int e = top + i * 20;
		unsigned int nm = *(volatile unsigned int *)(e + 0);
		unsigned int n  = *(volatile unsigned short *)(e + 8);
		unsigned int np = *(volatile unsigned int *)(e + 12);
		unsigned int sp2 = *(volatile unsigned int *)(e + 16);
		if (!nm || !n || !np || !sp2) continue;
		if (k_streq((const char *)nm, "IoFileMgrForUser")) {
			unsigned int k;
			lg_hex("io_n=", n);
			lg_hex("io_nidp=", np);
			lg_hex("io_stubp=", sp2);
			for (k = 0; k < n && k < 8; k++) {
				lg_hex("io_nid=", *(volatile unsigned int *)(np + k * 4));
			}
			lg_hex("w_00=", *(volatile unsigned int *)(sp2 + 0));
			lg_hex("w_04=", *(volatile unsigned int *)(sp2 + 4));
			lg_hex("w_08=", *(volatile unsigned int *)(sp2 + 8));
			lg_hex("w_0C=", *(volatile unsigned int *)(sp2 + 12));
			lg_hex("w_10=", *(volatile unsigned int *)(sp2 + 16));
			lg_hex("w_14=", *(volatile unsigned int *)(sp2 + 20));
			lg_hex("w_18=", *(volatile unsigned int *)(sp2 + 24));
			lg_hex("w_1C=", *(volatile unsigned int *)(sp2 + 28));
			lg_hex("w_20=", *(volatile unsigned int *)(sp2 + 32));
			lg_hex("w_24=", *(volatile unsigned int *)(sp2 + 36));
			return;
		}
	}
	lg_s("io_lib_not_found");
}
'''
marker = 'static int on_module_start(SceModule2 *mod)'
assert marker in src
src = src.replace(marker, helpers + '\n' + marker, 1)
old = '''		if (base) {
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
new = '''		if (base) {
			dump_io_stubs(mod);
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v186.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v186 written ok')
