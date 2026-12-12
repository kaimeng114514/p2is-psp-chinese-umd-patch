# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 277', '1, 276').replace('v277 (hook io open async, memory log)',
                                               'v276 (hook sceIoOpenAsync, log only)')
extra = r'''
/* ---- inline hook sceIoOpenAsync (v276, log only) ---- */
extern unsigned int sctrlHENFindFunction(const char *szMod, const char *szLib, unsigned int nid);
extern int hook_ioopen_async(unsigned, unsigned, unsigned, unsigned);
extern unsigned int hook_ioopen_async_0, hook_ioopen_async_1, hook_ioopen_async_target;
static volatile int io_hooked;
static volatile unsigned int io_n;
static volatile unsigned int io_log[20][4];
static volatile unsigned int io_ret[32];
static volatile int io_dumped;

void log_call(int id, unsigned a, unsigned b, unsigned c)
{
	if (id == 9) {
		if (io_n < 20) {
			const unsigned char *p = (const unsigned char *)a;
			unsigned int w0 = 0, w1 = 0, w2 = 0;
			if (p) { w0 = p[0] | (p[1] << 8) | (p[2] << 16) | (p[3] << 24); }
			if (p) { w1 = p[4] | (p[5] << 8) | (p[6] << 16) | (p[7] << 24); }
			if (p) { w2 = p[8] | (p[9] << 8) | (p[10] << 16) | (p[11] << 24); }
			io_log[io_n][0] = w0;
			io_log[io_n][1] = w1;
			io_log[io_n][2] = w2;
			io_log[io_n][3] = (unsigned int)b;
			io_n = io_n + 1;
		}
		return;
	}
}

void log_ret(int id, int r)
{
	if (id == 109 && io_n < 40) {
		io_ret[io_n & 31] = (unsigned int)r;
		io_n = io_n + 1;
	}
}

void io_dump(void)
{
	unsigned int q;
	for (q = 0; q < io_n && q < 20; q++) {
		lg_hex("io_path0=", io_log[q][0]);
		lg_hex("io_path1=", io_log[q][1]);
		lg_hex("io_path2=", io_log[q][2]);
		lg_hex("io_arg=", io_log[q][3]);
		lg_hex("io_ret=", io_ret[q & 31]);
	}
	lg_hex("io_total=", io_n);
}
'''
marker = 'static int cn_umd_devctl('
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
old = '''		if (base) {
			lg_hex("uhook=", (unsigned int)hook_umd_driver());'''
new = '''		if (base) {
			{
				unsigned int f = (unsigned int)sctrlHENFindFunction("sceIOFileManager",
					"IoFileMgrForKernel", 0x89AA9906u);
				lg_hex("io_f=", f);
				if (f) {
					hook_ioopen_async_0 = *(volatile unsigned int *)f;
					hook_ioopen_async_1 = *(volatile unsigned int *)(f + 4);
					hook_ioopen_async_target = f + 8;
					*(volatile unsigned int *)f = 0x08000000u |
						(((unsigned int)&hook_ioopen_async >> 2) & 0x03FFFFFFu);
					*(volatile unsigned int *)(f + 4) = 0;
					sceKernelDcacheWritebackAll();
					sceKernelIcacheInvalidateAll();
					io_hooked = 1;
					lg_s("io_hooked");
				}
			}
			lg_hex("uhook=", (unsigned int)hook_umd_driver());'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v277.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v277 ok')
