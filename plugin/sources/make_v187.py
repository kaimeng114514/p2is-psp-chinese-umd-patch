# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 187);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v187 (devctl stub hook, RAM-only records) ===')

helpers = r'''
/* ---- game sceIoDevctl stub hook, RAM-only (v187) ---- */
static unsigned int devctl_code[32];
static volatile unsigned int dc_rec[40 * 5];
static volatile unsigned int dc_count;

void cn_devctl_rec(unsigned int fd, unsigned int cmd, unsigned int indata,
                   unsigned int inlen, unsigned int outdata, unsigned int outlen)
{
	unsigned int n = dc_count;
	unsigned int slot = n % 40;
	dc_rec[slot * 5 + 0] = fd;
	dc_rec[slot * 5 + 1] = cmd;
	dc_rec[slot * 5 + 2] = indata;
	dc_rec[slot * 5 + 3] = inlen;
	dc_rec[slot * 5 + 4] = ((outlen & 0xFFFFu) << 16) | (outdata & 0xFFFFu);
	dc_count = n + 1;
}

static int build_devctl_hook(unsigned int syscall_word)
{
	unsigned int *c = devctl_code;
	unsigned int fn = (unsigned int)cn_devctl_rec;
	int i = 0;
	c[i++] = 0x27BDFFC0u;
	c[i++] = 0xAFBF003Cu;
	c[i++] = 0xAFA40038u;
	c[i++] = 0xAFA50034u;
	c[i++] = 0xAFA60030u;
	c[i++] = 0xAFA7002Cu;
	c[i++] = 0x8FA80050u;
	c[i++] = 0xAFA80028u;
	c[i++] = 0x8FA80054u;
	c[i++] = 0xAFA80024u;
	c[i++] = 0x8FA80028u;
	c[i++] = 0xAFA80010u;
	c[i++] = 0x8FA80024u;
	c[i++] = 0xAFA80014u;
	c[i++] = 0x0C000000u | ((fn >> 2) & 0x03FFFFFFu);
	c[i++] = 0x00000000u;
	c[i++] = 0x8FA40038u;
	c[i++] = 0x8FA50034u;
	c[i++] = 0x8FA60030u;
	c[i++] = 0x8FA7002Cu;
	c[i++] = syscall_word;
	c[i++] = 0x8FBF003Cu;
	c[i++] = 0x27BD0040u;
	c[i++] = 0x03E00008u;
	c[i++] = 0x00000000u;
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	return i;
}

static int hook_game_devctl(SceModule2 *m)
{
	unsigned int top = m->stub_top, size = m->stub_size;
	unsigned int i, cnt;
	if (!top || size < 20) return -1;
	cnt = size / 20;
	for (i = 0; i < cnt; i++) {
		unsigned int e = top + i * 20;
		unsigned int nm = *(volatile unsigned int *)(e + 0);
		unsigned int n  = *(volatile unsigned short *)(e + 8);
		unsigned int np = *(volatile unsigned int *)(e + 12);
		unsigned int sp2 = *(volatile unsigned int *)(e + 16);
		if (!nm || !n || !np || !sp2) continue;
		if (k_streq((const char *)nm, "IoFileMgrForUser")) {
			unsigned int k;
			for (k = 0; k < n; k++) {
				unsigned int nid = *(volatile unsigned int *)(np + k * 4);
				if (nid == 0x54F5FB11u) {
					unsigned int stub = sp2 + 8 * k + 4;
					unsigned int w = *(volatile unsigned int *)stub;
					unsigned int ent;
					lg_hex("dce_stub=", stub);
					lg_hex("dce_word=", w);
					lg_hex("dce_rec=", (unsigned int)dc_rec);
					if ((w & 0x3Fu) != 0x0Cu) return -2;
					ent = build_devctl_hook(w);
					*(volatile unsigned int *)stub =
						0x08000000u | (((unsigned int)devctl_code >> 2) & 0x03FFFFFFu);
					sceKernelDcacheWritebackAll();
					sceKernelIcacheInvalidateAll();
					lg_hex("dce_ent=", ent);
					lg_s("dce_hooked");
					return 0;
				}
			}
			return -3;
		}
	}
	return -4;
}
'''
marker = 'static int on_module_start(SceModule2 *mod)'
assert marker in src
src = src.replace(marker, helpers + '\n' + marker, 1)
old = '''		if (base) {
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
new = '''		if (base) {
			lg_hex("devhook=", (unsigned int)hook_game_devctl(mod));
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v187.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v187 written ok')
