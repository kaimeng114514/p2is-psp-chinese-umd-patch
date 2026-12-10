# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 185);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v185 (devctl stub hook, dynamic code in BSS) ===')

helpers = r'''
/* ---- game sceIoDevctl stub hook with dynamic code (v185) ---- */
static unsigned int devctl_code[32];
static int devctl_logs = 0;

void cn_devctl_log(unsigned int fd, unsigned int cmd, unsigned int indata,
                   unsigned int inlen, unsigned int outdata, unsigned int outlen)
{
	if (devctl_logs >= 60) return;
	devctl_logs++;
	lg_hex("dc_fd=", fd);
	lg_hex("dc_cmd=", cmd);
	lg_hex("dc_in=", indata);
	lg_hex("dc_inlen=", inlen);
	lg_hex("dc_out=", outdata);
	lg_hex("dc_outlen=", outlen);
}

static int build_devctl_hook(unsigned int syscall_word)
{
	unsigned int *c = devctl_code;
	unsigned int fn = (unsigned int)cn_devctl_log;
	int i = 0;
	c[i++] = 0x27BDFFC0u;              /* addiu sp,sp,-64 */
	c[i++] = 0xAFBF003Cu;              /* sw ra,60(sp) */
	c[i++] = 0xAFA40038u;              /* sw a0,56(sp) */
	c[i++] = 0xAFA50034u;              /* sw a1,52(sp) */
	c[i++] = 0xAFA60030u;              /* sw a2,48(sp) */
	c[i++] = 0xAFA7002Cu;              /* sw a3,44(sp) */
	c[i++] = 0x8FA80050u;              /* lw t0,80(sp) outdata */
	c[i++] = 0xAFA80028u;              /* sw t0,40(sp) */
	c[i++] = 0x8FA80054u;              /* lw t0,84(sp) outlen */
	c[i++] = 0xAFA80024u;              /* sw t0,36(sp) */
	c[i++] = 0x8FA80028u;              /* lw t0,40(sp) */
	c[i++] = 0xAFA80010u;              /* sw t0,16(sp) */
	c[i++] = 0x8FA80024u;              /* lw t0,36(sp) */
	c[i++] = 0xAFA80014u;              /* sw t0,20(sp) */
	c[i++] = 0x0C000000u | ((fn >> 2) & 0x03FFFFFFu);  /* jal cn_devctl_log */
	c[i++] = 0x00000000u;
	c[i++] = 0x8FA40038u;              /* lw a0,56(sp) */
	c[i++] = 0x8FA50034u;              /* lw a1,52(sp) */
	c[i++] = 0x8FA60030u;              /* lw a2,48(sp) */
	c[i++] = 0x8FA7002Cu;              /* lw a3,44(sp) */
	c[i++] = syscall_word;             /* original syscall */
	c[i++] = 0x8FBF003Cu;              /* lw ra,60(sp) */
	c[i++] = 0x27BD0040u;              /* addiu sp,sp,64 */
	c[i++] = 0x03E00008u;              /* jr ra */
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
					lg_hex("devctl_stub=", stub);
					lg_hex("devctl_word=", w);
					if ((w & 0x3Fu) != 0x0Cu) return -2;
					ent = build_devctl_hook(w);
					lg_hex("devctl_code=", (unsigned int)devctl_code);
					lg_hex("devctl_ent=", ent);
					*(volatile unsigned int *)stub =
						0x08000000u | (((unsigned int)devctl_code >> 2) & 0x03FFFFFFu);
					sceKernelDcacheWritebackAll();
					sceKernelIcacheInvalidateAll();
					lg_s("devctl_hooked");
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
io.open(BASE + r'\main_v185.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v185 written ok')
