# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v169.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 184);')
src = src.replace('=== P2CN patch v169 (+ corrected legend strings) ===',
                  '=== P2CN patch v184 (game sceIoDevctl stub hook, logging) ===')

helpers = r'''
/* ---- game sceIoDevctl stub hook (v184) ---- */
extern void cn_devctl_hook(void);
extern unsigned int cn_devctl_syscall;

static int devctl_logs = 0;

void cn_devctl_log(unsigned int fd, unsigned int cmd, unsigned int indata,
                   unsigned int inlen, unsigned int outdata, unsigned int outlen)
{
	if (devctl_logs >= 40) return;
	devctl_logs++;
	if (devctl_logs <= 40) {
		lg_hex("dc_fd=", fd);
		lg_hex("dc_cmd=", cmd);
		lg_hex("dc_in=", indata);
		lg_hex("dc_inlen=", inlen);
		lg_hex("dc_out=", outdata);
		lg_hex("dc_outlen=", outlen);
	}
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
				if (nid == 0x54F5FB11u) {   /* sceIoDevctl */
					unsigned int stub = sp2 + 8 * k + 4;
					unsigned int w = *(volatile unsigned int *)stub;
					lg_hex("devctl_stub=", stub);
					lg_hex("devctl_word=", w);
					if ((w & 0x3Fu) == 0x0Cu) {
						*(volatile unsigned int *)cn_devctl_syscall = w;
						*(volatile unsigned int *)stub =
							0x08000000u | (((unsigned int)cn_devctl_hook >> 2) & 0x03FFFFFFu);
						sceKernelDcacheWritebackAll();
						sceKernelIcacheInvalidateAll();
						lg_s("devctl_hooked");
						return 0;
					}
					return -2;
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
io.open(BASE + r'\main_v184.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v184 written ok')
