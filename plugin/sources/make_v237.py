# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 237').replace('v226 (keep driver ret; gallery fix)',
                                               'v237 (probe sceMpeg_library functions)')
extra = r'''
/* ---- probe sceMpeg_library (v237) ---- */
extern unsigned int sctrlHENFindFunction(const char *szMod, const char *szLib, unsigned int nid);
static volatile int mpl_seen;
static volatile int mpl_probed;

static void probe_mpl(void)
{
	unsigned int nids[8] = { 0x682A619Bu, 0xD8C5F121u, 0x21FF80E4u, 0x611E9E11u,
	                         0xFE246728u, 0x0E3C2E9Du, 0xB240A59Eu, 0x37295ED8u };
	const char *mods[2] = { "sceMpeg_library", "sceMpeg" };
	const char *libs[2] = { "sceMpeg", "sceMpeg_library" };
	int a, b, k;
	mpl_probed = 1;
	for (a = 0; a < 2; a++) {
		for (b = 0; b < 2; b++) {
			if (a == 1 && b == 1) continue;
			for (k = 0; k < 8; k++) {
				unsigned int f = (unsigned int)sctrlHENFindFunction(mods[a], libs[b], nids[k]);
				if (f) {
					lg_hex("pf_mod=", (unsigned int)a);
					lg_hex("pf_lib=", (unsigned int)b);
					lg_hex("pf_nid=", nids[k]);
					lg_hex("pf_addr=", f);
				}
			}
		}
	}
	lg_s("probe_done");
}
'''
marker = 'static int cn_umd_devctl('
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
# handler flag (memory only)
old = '''	if (mod && k_streq(mod->modname, "pspsys") && !installed) {'''
new = '''	if (mod && k_streq(mod->modname, "sceMpeg_library")) {
		mpl_seen = 1;
	}
	if (mod && k_streq(mod->modname, "pspsys") && !installed) {'''
assert old in src
src = src.replace(old, new, 1)
# probe from devctl in game thread
old2 = '''			if (off >= s && off < e) {'''
new2 = '''			if (off >= s && off < e) {
				if (mpl_seen && !mpl_probed) probe_mpl();'''
assert old2 in src
src = src.replace(old2, new2, 1)
io.open(BASE + r'\main_v237.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v237 ok')
