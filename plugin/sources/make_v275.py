# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 275').replace('v226 (keep driver ret; gallery fix)',
                                               'v275 (probe IoFileManager kernel exports)')
extra = r'''
/* ---- probe IoFileManager exports (v275) ---- */
extern unsigned int sctrlHENFindFunction(const char *szMod, const char *szLib, unsigned int nid);
static volatile int kp_done;

static void kp_probe(void)
{
	unsigned int nids[10] = {
		0x6A638D83u, 0x109F50BCu, 0x27EB27B8u, 0xA0B5A7C2u, 0x71B19E77u,
		0x89AA9906u, 0xE23EEC33u, 0x810C4BC3u, 0xFF5940B6u, 0x54F5FB11u
	};
	static const char *mods[2] = { "sceIOFileManager", "sceIoFileManager" };
	static const char *libs[3] = { "sceIoFileManager", "IoFileMgrForKernel", "sceIoFileMgr" };
	int m, l, k;
	kp_done = 1;
	for (m = 0; m < 2; m++) {
		for (l = 0; l < 3; l++) {
			for (k = 0; k < 10; k++) {
				unsigned int f = (unsigned int)sctrlHENFindFunction(mods[m], libs[l], nids[k]);
				if (f) {
					lg_hex("kp_m=", (unsigned int)m);
					lg_hex("kp_l=", (unsigned int)l);
					lg_hex("kp_nid=", nids[k]);
					lg_hex("kp_addr=", f);
				}
			}
		}
	}
	lg_s("kp_done");
}
'''
marker = 'static int cn_umd_devctl('
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
old = '''		if (base) {
			lg_hex("uhook=", (unsigned int)hook_umd_driver());'''
new = '''		if (base) {
			kp_probe();
			lg_hex("uhook=", (unsigned int)hook_umd_driver());'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v275.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v275 ok')
