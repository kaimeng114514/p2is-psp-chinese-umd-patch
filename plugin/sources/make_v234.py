# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 234').replace('v226 (keep driver ret; gallery fix)',
                                               'v234 (install mpeg hooks lazily from devctl)')
src = src.replace('#include "cn_movie_lba.h"', '#include "cn_movie_lba.h"')

extra = r'''
/* ---- sceMpeg API trampoline logger (v234, lazy install) ---- */
extern unsigned int sctrlHENFindFunction(const char *szMod, const char *szLib, unsigned int nid);
extern unsigned int hook_mpeginit, hook_mpegcreate, hook_qso, hook_qss;
extern unsigned int hook_getavcau, hook_avcdecode, hook_ringput, hook_ringconstruct;
extern unsigned int hook_mpeginit_0, hook_mpeginit_1, hook_mpeginit_target;
extern unsigned int hook_mpegcreate_0, hook_mpegcreate_1, hook_mpegcreate_target;
extern unsigned int hook_qso_0, hook_qso_1, hook_qso_target;
extern unsigned int hook_qss_0, hook_qss_1, hook_qss_target;
extern unsigned int hook_getavcau_0, hook_getavcau_1, hook_getavcau_target;
extern unsigned int hook_avcdecode_0, hook_avcdecode_1, hook_avcdecode_target;
extern unsigned int hook_ringput_0, hook_ringput_1, hook_ringput_target;
extern unsigned int hook_ringconstruct_0, hook_ringconstruct_1, hook_ringconstruct_target;

static volatile unsigned int mp_n;
static volatile int mp_done;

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
	if (!f) return 0;
	*o0 = *(volatile unsigned int *)f;
	*o1 = *(volatile unsigned int *)(f + 4);
	*tgt = f + 8;
	*(volatile unsigned int *)f = 0x08000000u | ((stub_addr >> 2) & 0x03FFFFFFu);
	*(volatile unsigned int *)(f + 4) = 0;
	return f;
}

static int install_mp_hooks(void)
{
	unsigned int n = 0;
	n |= patch_mp(0x682A619Bu, (unsigned int)&hook_mpeginit, &hook_mpeginit_0, &hook_mpeginit_1, &hook_mpeginit_target);
	n |= patch_mp(0xD8C5F121u, (unsigned int)&hook_mpegcreate, &hook_mpegcreate_0, &hook_mpegcreate_1, &hook_mpegcreate_target);
	n |= patch_mp(0x21FF80E4u, (unsigned int)&hook_qso, &hook_qso_0, &hook_qso_1, &hook_qso_target);
	n |= patch_mp(0x611E9E11u, (unsigned int)&hook_qss, &hook_qss_0, &hook_qss_1, &hook_qss_target);
	n |= patch_mp(0xFE246728u, (unsigned int)&hook_getavcau, &hook_getavcau_0, &hook_getavcau_1, &hook_getavcau_target);
	n |= patch_mp(0x0E3C2E9Du, (unsigned int)&hook_avcdecode, &hook_avcdecode_0, &hook_avcdecode_1, &hook_avcdecode_target);
	n |= patch_mp(0xB240A59Eu, (unsigned int)&hook_ringput, &hook_ringput_0, &hook_ringput_1, &hook_ringput_target);
	n |= patch_mp(0x37295ED8u, (unsigned int)&hook_ringconstruct, &hook_ringconstruct_0, &hook_ringconstruct_1, &hook_ringconstruct_target);
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	mp_done = 1;
	lg_hex("mp_lazy=", n);
	return n ? 1 : 0;
}
'''
marker = 'static int cn_umd_devctl('
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
# lazy install when a movie read happens
old = '''			if (off >= s && off < e) {'''
new = '''			if (off >= s && off < e) {
				if (!mp_done) install_mp_hooks();'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v234.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v234 ok')
