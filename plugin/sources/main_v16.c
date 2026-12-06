/*
 * P2CN Patch v16 - pinpoint the crash.
 *
 * Steps are logged one by one and the trampoline is exercised *before* any
 * code is patched, so the log stops exactly at the failing step:
 *   1 boot
 *   2 real_open resolved
 *   3 trampoline built (4 prologue words + jump back)
 *   4 trampoline self-test: open the log file through it
 *   5 only then patch the function entry
 * Trampolines live in .text instead of .bss in case data pages are not
 * executable on this firmware.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 16);
PSP_MAIN_THREAD_ATTR(0);

#define NID_sceIoOpen       0x109F50BC
#define NID_sceIoOpenAsync  0x89AA9906

extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);
extern void sceKernelDcacheWritebackAll(void);
extern void sceKernelIcacheInvalidateAll(void);

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);

#define LOGFILE  "ms0:/P2CN/p2cn.log"
#define CN_CPK   "ms0:/P2CN/P2PT_ALL.cpk"

static io_open_t real_open, real_open_async;
static io_open_t log_open_fn;

/* keep the trampolines in the executable section */
static unsigned int tramp_open[8]   __attribute__((section(".text"), aligned(16)));
static unsigned int tramp_open_a[8] __attribute__((section(".text"), aligned(16)));

static int seen, redirected;

/* ---------- logging ---------- */

static void raw_write(const char *s, int len)
{
	int fd;
	if (!log_open_fn || len <= 0) return;
	fd = log_open_fn(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	if (fd >= 0) {
		sceIoWrite(fd, s, len);
		sceIoClose(fd);
	}
}

static void lg_s(const char *s)
{
	int n = 0;
	while (s && s[n]) n++;
	raw_write(s, n);
	raw_write("\r\n", 2);
}

static void lg_hex(const char *k, unsigned int v)
{
	static const char d[] = "0123456789ABCDEF";
	char b[16];
	int i, n = 0;
	while (k && k[n]) n++;
	raw_write(k, n);
	for (i = 0; i < 8; i++) b[i] = d[(v >> ((7 - i) * 4)) & 0xF];
	b[8] = 0;
	lg_s(b);
}

/* ---------- helpers ---------- */

static char lowc(char c) { return (c >= 'A' && c <= 'Z') ? (char)(c - 'A' + 'a') : c; }
static int k_contains(const char *hay, const char *needle)
{
	int i, j;
	if (!hay || !needle) return 0;
	for (i = 0; hay[i]; i++) {
		for (j = 0; needle[j]; j++) {
			if (!hay[i + j]) return 0;
			if (lowc(hay[i + j]) != lowc(needle[j])) break;
		}
		if (!needle[j]) return 1;
	}
	return 0;
}
static int hexval(char c)
{
	if (c >= '0' && c <= '9') return c - '0';
	if (c >= 'a' && c <= 'f') return c - 'a' + 10;
	if (c >= 'A' && c <= 'F') return c - 'A' + 10;
	return -1;
}
static long parse_size_field(const char *s)
{
	int i, j; long v = 0; int d = 0;
	if (!s) return -1;
	for (i = 0; s[i]; i++) {
		if (s[i] == '_' && lowc(s[i+1]) == 's' && lowc(s[i+2]) == 'i' && lowc(s[i+3]) == 'z' &&
		    lowc(s[i+4]) == 'e' && lowc(s[i+5]) == '0' && lowc(s[i+6]) == 'x') {
			j = i + 7;
			while (hexval(s[j]) >= 0) { v = (v << 4) | hexval(s[j]); j++; d++; }
			return d ? v : -1;
		}
	}
	return -1;
}

#define CPK_SIZE_JP  0x0EE454B0u
#define CPK_TOL      0x02000000u
static int size_is_cpk(long sz)
{
	unsigned long u = (unsigned long)sz;
	unsigned long d;
	if (u == 0x0F1FE6A0ul) return 0;
	d = u > CPK_SIZE_JP ? u - CPK_SIZE_JP : CPK_SIZE_JP - u;
	return d <= CPK_TOL;
}
static int wants_redirect(const char *f)
{
	long sz;
	if (!f) return 0;
	if (k_contains(f, "P2PT_ALL")) return 1;
	if (k_contains(f, "sce_lbn")) { sz = parse_size_field(f); if (sz > 0 && size_is_cpk(sz)) return 1; }
	return 0;
}

/* ---------- hooks ---------- */

static int hook_open(const char *file, int flags, SceMode mode)
{
	int fd;
	seen++;
	if (wants_redirect(file)) {
		fd = ((io_open_t)tramp_open)(CN_CPK, flags, mode);
		if (fd >= 0) { redirected++; lg_s("REDIR hit"); return fd; }
		lg_s("REDIR failed");
	}
	return ((io_open_t)tramp_open)(file, flags, mode);
}

static int hook_open_a(const char *file, int flags, SceMode mode)
{
	if (wants_redirect(file)) {
		int fd = ((io_open_t)tramp_open_a)(CN_CPK, flags, mode);
		if (fd >= 0) { redirected++; lg_s("REDIRA hit"); return fd; }
	}
	return ((io_open_t)tramp_open_a)(file, flags, mode);
}

/* ---------- trampoline build ---------- */

static void emit_jump(unsigned int *p, unsigned int dest)
{
	p[0] = 0x3C190000u | ((dest >> 16) & 0xFFFFu);
	p[1] = 0x37390000u | (dest & 0xFFFFu);
	p[2] = 0x03200008u;
	p[3] = 0x00000000u;
}

static int build_tramp(unsigned int target, unsigned int *tramp)
{
	unsigned int *t = (unsigned int *)target;
	int i;
	for (i = 0; i < 4; i++) tramp[i] = t[i];
	emit_jump(tramp + 4, target + 16);
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	return 1;
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	int fd;

	(void)args; (void)argp;

	log_open_fn = (io_open_t)sceIoOpen;
	lg_s("[1] boot v16");

	real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	log_open_fn = (io_open_t)sceIoOpen;
	lg_hex("[2] real_open=", (unsigned int)real_open);
	if (!real_open) return 0;

	build_tramp((unsigned int)real_open, tramp_open);
	log_open_fn = (io_open_t)sceIoOpen;
	lg_hex("[3] tramp@", (unsigned int)tramp_open);
	lg_hex("[3] orig0=", ((unsigned int *)real_open)[0]);

	log_open_fn = (io_open_t)sceIoOpen;
	lg_s("[4] calling tramp now");
	fd = ((io_open_t)tramp_open)(LOGFILE, PSP_O_RDONLY, 0);
	log_open_fn = (io_open_t)sceIoOpen;
	lg_hex("[4] tramp ok, fd=", (unsigned int)fd);
	if (fd >= 0) sceIoClose(fd);

	emit_jump((unsigned int *)real_open, (unsigned int)hook_open);
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	log_open_fn = (io_open_t)tramp_open;
	lg_s("[5] entry patched");

	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	return 0;
}
