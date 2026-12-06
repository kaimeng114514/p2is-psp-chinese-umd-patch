/*
 * P2CN Patch v12 - redirect sceIoOpen by patching the masked syscall dispatch
 * table found by the v11 scan.
 *
 * v11 found, on 6.60 PRO-B10:
 *   0x8802AA74 -> 0x08052ED0   (sceIoOpen, masked form)
 *   0x8802AA18 -> 0x08052F58   (sceIoOpenAsync, masked form)
 * The table stores function pointers with the top nibble cleared, which is why
 * an address scan for 0x88xxxxxx never found it and why sctrlHENPatchSyscall
 * (which masks the value but then stores the full new address) had no effect.
 *
 * v12:
 *   - installs the v5 inline hook (kernel callers)
 *   - overwrites those two table slots with the masked address of our hooks
 *   - logs the old/new values; every open that reaches the hook is appended
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 12);
PSP_MAIN_THREAD_ATTR(0);

#define NID_sceIoOpen       0x109F50BC
#define NID_sceIoOpenAsync  0x89AA9906

extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);
extern void sceKernelDcacheWritebackAll(void);
extern void sceKernelIcacheInvalidateAll(void);

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);

#define LOGFILE  "ms0:/P2CN/p2cn.log"
#define CN_CPK   "ms0:/P2CN/P2PT_ALL.cpk"

#define SLOT_OPEN   0x8802AA74u
#define SLOT_OPEN_A 0x8802AA18u

static int log_fd = -1;
static int log_budget = 8000;
static int seen, redirected;

static io_open_t real_open, real_open_async;
static unsigned int tramp_open[8]   __attribute__((aligned(16)));
static unsigned int tramp_open_a[8] __attribute__((aligned(16)));

/* ---------- helpers ---------- */

static char lowc(char c) { return (c >= 'A' && c <= 'Z') ? (char)(c - 'A' + 'a') : c; }
static int k_len(const char *s) { int n = 0; while (s && s[n]) n++; return n; }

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

static void lg(const char *s, int len)
{
	if (log_fd < 0 || len <= 0 || log_budget <= 0) return;
	if (len > log_budget) len = log_budget;
	log_budget -= len;
	sceIoWrite(log_fd, s, len);
}
static void lg_s(const char *s) { lg(s, k_len(s)); lg("\r\n", 2); }
static void lg_hex(const char *k, unsigned int v)
{
	static const char d[] = "0123456789ABCDEF";
	char b[16]; int i;
	lg(k, k_len(k));
	for (i = 0; i < 8; i++) b[i] = d[(v >> ((7 - i) * 4)) & 0xF];
	b[8] = 0; lg_s(b);
}
static void lg_text(const char *k, const char *v, int maxlen)
{
	char b[96]; int i;
	lg(k, k_len(k));
	for (i = 0; i < maxlen - 1 && v[i]; i++) { char c = v[i]; b[i] = (c >= 32 && c < 127) ? c : '.'; }
	b[i] = 0; lg_s(b);
}

/* ---------- detection ---------- */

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
	if (seen <= 40) lg_text("OPEN ", file, 72);
	if (wants_redirect(file)) {
		fd = real_open(CN_CPK, flags, mode);
		if (fd >= 0) { redirected++; lg_text("REDIR ", file, 72); return fd; }
		lg_text("REDIR-FAIL ", file, 72);
	}
	return real_open(file, flags, mode);
}

static int hook_open_a(const char *file, int flags, SceMode mode)
{
	if (wants_redirect(file)) {
		int fd = real_open_async(CN_CPK, flags, mode);
		if (fd >= 0) { redirected++; lg_text("REDIRA ", file, 72); return fd; }
	}
	return real_open_async(file, flags, mode);
}

static void emit_jump(unsigned int *p, unsigned int dest)
{
	p[0] = 0x3C190000u | ((dest >> 16) & 0xFFFFu);
	p[1] = 0x37390000u | (dest & 0xFFFFu);
	p[2] = 0x03200008u;
	p[3] = 0x00000000u;
}

static int safe_prologue(unsigned int *t)
{
	int i;
	for (i = 0; i < 4; i++) {
		unsigned int w = t[i], op = w >> 26, fn = w & 0x3F;
		if (op == 0x02 || op == 0x03 || op == 0x04 || op == 0x05 ||
		    op == 0x06 || op == 0x07 || op == 0x01) return 0;
		if (op == 0 && (fn == 0x08 || fn == 0x09)) return 0;
	}
	return 1;
}

static int install_inline(unsigned int target, void *hook, unsigned int *tramp, const char *tag)
{
	unsigned int *t = (unsigned int *)target;
	int i;
	if (!target) return 0;
	if (!safe_prologue(t)) { lg_text("UNSAFE ", tag, 40); return 0; }
	for (i = 0; i < 4; i++) tramp[i] = t[i];
	emit_jump(tramp + 4, target + 16);
	emit_jump(t, (unsigned int)hook);
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_text("HOOKED ", tag, 40);
	return 1;
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	unsigned int *slot;
	unsigned int old;

	(void)args; (void)argp;

	log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_TRUNC, 0777);
	if (log_fd < 0)
		log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	lg_s("=== P2CN patch v12 boot ===");

	real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	real_open_async = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpenAsync);
	lg_hex("real_open  = ", (unsigned int)real_open);
	lg_hex("real_open_a= ", (unsigned int)real_open_async);

	install_inline((unsigned int)real_open, (void *)hook_open, tramp_open, "inline sceIoOpen");
	install_inline((unsigned int)real_open_async, (void *)hook_open_a, tramp_open_a, "inline sceIoOpenAsync");

	/* patch the masked dispatch slots */
	slot = (unsigned int *)SLOT_OPEN;
	old = *slot;
	lg_hex("slot_open old = ", old);
	*slot = ((unsigned int)hook_open) & 0x0FFFFFFFu;
	lg_hex("slot_open new = ", *slot);

	slot = (unsigned int *)SLOT_OPEN_A;
	old = *slot;
	lg_hex("slot_open_a old = ", old);
	*slot = ((unsigned int)hook_open_a) & 0x0FFFFFFFu;
	lg_hex("slot_open_a new = ", *slot);

	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();

	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_hex("STOP seen=", (unsigned int)seen);
	lg_hex("STOP redir=", (unsigned int)redirected);
	sceIoClose(log_fd);
	return 0;
}
