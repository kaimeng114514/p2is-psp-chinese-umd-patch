# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 230').replace('v226 (keep driver ret; gallery fix)',
                                               'v230 (sceMpeg API trampoline logger)')

extra = r'''
/* ---- sceMpeg API trampoline logger (v230) ---- */
extern unsigned int sctrlHENFindFunction(const char *szMod, const char *szLib, unsigned int nid);

extern int hook_mpeginit(unsigned, unsigned, unsigned, unsigned);
extern int hook_mpegcreate(unsigned, unsigned, unsigned, unsigned);
extern int hook_qso(unsigned, unsigned, unsigned, unsigned);
extern int hook_qss(unsigned, unsigned, unsigned, unsigned);
extern int hook_getavcau(unsigned, unsigned, unsigned, unsigned);
extern int hook_avcdecode(unsigned, unsigned, unsigned, unsigned);
extern int hook_ringput(unsigned, unsigned, unsigned, unsigned);
extern int hook_ringconstruct(unsigned, unsigned, unsigned, unsigned);

extern unsigned int hook_mpeginit_0, hook_mpeginit_1, hook_mpeginit_target;
extern unsigned int hook_mpegcreate_0, hook_mpegcreate_1, hook_mpegcreate_target;
extern unsigned int hook_qso_0, hook_qso_1, hook_qso_target;
extern unsigned int hook_qss_0, hook_qss_1, hook_qss_target;
extern unsigned int hook_getavcau_0, hook_getavcau_1, hook_getavcau_target;
extern unsigned int hook_avcdecode_0, hook_avcdecode_1, hook_avcdecode_target;
extern unsigned int hook_ringput_0, hook_ringput_1, hook_ringput_target;
extern unsigned int hook_ringconstruct_0, hook_ringconstruct_1, hook_ringconstruct_target;

static volatile unsigned int mp_n;

void log_call(int id, unsigned a, unsigned b, unsigned c)
{
	if (mp_n >= 120) return;
	lg_hex("mp_id=", (unsigned int)id);
	lg_hex("mp_a=", a);
	lg_hex("mp_b=", b);
	lg_hex("mp_c=", c);
	mp_n = mp_n + 1;
}

void log_ret(int id, int r)
{
	if (mp_n >= 400) return;
	lg_hex("mr_id=", (unsigned int)id);
	lg_hex("mr_v=", (unsigned int)r);
	mp_n = mp_n + 1;
}

static unsigned int patch_mp(unsigned int nid, unsigned int stub_addr,
                             unsigned int *o0, unsigned int *o1, unsigned int *tgt)
{
	unsigned int f = (unsigned int)sctrlHENFindFunction("sceMpeg", "sceMpeg", nid);
	if (!f) { lg_hex("mp_miss=", nid); return 0; }
	*o0 = *(volatile unsigned int *)f;
	*o1 = *(volatile unsigned int *)(f + 4);
	*tgt = f + 8;
	*(volatile unsigned int *)f = 0x08000000u | ((stub_addr >> 2) & 0x03FFFFFFu);
	*(volatile unsigned int *)(f + 4) = 0;
	lg_hex("mp_found=", f);
	lg_hex("mp_orig0=", *o0);
	return f;
}

static void install_mp_hooks(void)
{
	unsigned int n;
	n = patch_mp(0x682A619Bu, (unsigned int)&hook_mpeginit, &hook_mpeginit_0, &hook_mpeginit_1, &hook_mpeginit_target);
	n = patch_mp(0xD8C5F121u, (unsigned int)&hook_mpegcreate, &hook_mpegcreate_0, &hook_mpegcreate_1, &hook_mpegcreate_target);
	n = patch_mp(0x21FF80E4u, (unsigned int)&hook_qso, &hook_qso_0, &hook_qso_1, &hook_qso_target);
	n = patch_mp(0x611E9E11u, (unsigned int)&hook_qss, &hook_qss_0, &hook_qss_1, &hook_qss_target);
	n = patch_mp(0xFE246728u, (unsigned int)&hook_getavcau, &hook_getavcau_0, &hook_getavcau_1, &hook_getavcau_target);
	n = patch_mp(0x0E3C2E9Du, (unsigned int)&hook_avcdecode, &hook_avcdecode_0, &hook_avcdecode_1, &hook_avcdecode_target);
	n = patch_mp(0xB240A59Eu, (unsigned int)&hook_ringput, &hook_ringput_0, &hook_ringput_1, &hook_ringput_target);
	n = patch_mp(0x37295ED8u, (unsigned int)&hook_ringconstruct, &hook_ringconstruct_0, &hook_ringconstruct_1, &hook_ringconstruct_target);
	(void)n;
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_s("mp_hooked");
}
'''
marker = 'static int on_module_start(SceModule2 *mod)'
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
old = '''		if (base) {
			lg_hex("uhook=", (unsigned int)hook_umd_driver());'''
new = '''		if (base) {
			install_mp_hooks();
			lg_hex("uhook=", (unsigned int)hook_umd_driver());'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v230.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v230 ok')
