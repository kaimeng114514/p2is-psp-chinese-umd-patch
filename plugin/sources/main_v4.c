/*
 * P2CN Patch v4 - LayeredFS-style file redirection for Persona 2: Innocent Sin (PSP)
 *
 * Findings so far (6.60 PRO-B10, retail ULJM-05759 UMD):
 *  - the module loads and runs in kernel mode
 *  - sctrlHENPatchSyscall() reports success but the game's opens still do not
 *    reach the hook (no OPEN lines at all in the log)
 *  - IoFileMgrForUser::sceIoOpen and IoFileMgrForKernel::sceIoOpen resolve to
 *    the very same kernel address (0x88052ED0 on this unit)
 *
 * v4 therefore stops trusting sctrlHENPatchSyscall and does two things itself:
 *  1. locate the kernel syscall table (Cop0 $12 + 0x10, same as PRO-C does) and
 *     patch the entry that points at sceIoOpen directly
 *  2. inline-hook sceIoOpen: copy its first 4 instructions into a trampoline,
 *     then overwrite the entry with a jump to our hook
 * Every step is logged, including the original first instructions, so the log
 * is enough to see exactly what worked.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 4);
PSP_MAIN_THREAD_ATTR(0);

#define NID_sceIoOpen       0x109F50BC
#define NID_sceIoOpenAsync  0x89AA9906

extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);
extern void sctrlHENPatchSyscall(unsigned int addr, void *newaddr);
extern void sceKernelDcacheWritebackAll(void);
extern void sceKernelIcacheInvalidateAll(void);

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);

static io_open_t real_user_open, real_kern_open;
static io_open_t real_user_open_async, real_kern_open_async;

#define CN_CPK   "ms0:/P2CN/P2PT_ALL.cpk"
#define LOGFILE  "ms0:/P2CN/p2cn.log"

static int log_fd = -1;
static int log_budget = 8000;
static int seen_count;
static int redirected;

/* trampolines: copied prologue + jump back to original+16 */
static unsigned int tramp_open[8]  __attribute__((aligned(16)));
static unsigned int tramp_open_a[8] __attribute__((aligned(16)));

/* ---------- helpers ---------- */

static char lowc(char c)
{
	if (c >= 'A' && c <= 'Z') return (char)(c - 'A' + 'a');
	return c;
}

static int k_len(const char *s)
{
	int n = 0;
	while (s && s[n]) n++;
	return n;
}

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
	int i, j;
	long v = 0;
	int digits = 0;
	if (!s) return -1;
	for (i = 0; s[i]; i++) {
		if (s[i] == '_' && lowc(s[i + 1]) == 's' && lowc(s[i + 2]) == 'i' &&
		    lowc(s[i + 3]) == 'z' && lowc(s[i + 4]) == 'e' &&
		    lowc(s[i + 5]) == '0' && lowc(s[i + 6]) == 'x') {
			j = i + 7;
			while (hexval(s[j]) >= 0) { v = (v << 4) | hexval(s[j]); j++; digits++; }
			return digits ? v : -1;
		}
	}
	return -1;
}

/* ---------- logging ---------- */

static void lg(const char *s, int len)
{
	if (log_fd < 0 || len <= 0 || log_budget <= 0) return;
	if (len > log_budget) len = log_budget;
	log_budget -= len;
	sceIoWrite(log_fd, s, len);
}

static void lg_s(const char *s) { lg(s, k_len(s)); lg("\r\n", 2); }

static void lg_kv(const char *k, const char *v)
{
	lg(k, k_len(k));
	lg(v ? v : "(null)", k_len(v));
	lg("\r\n", 2);
}

static void lg_hex(const char *k, unsigned int v)
{
	static const char dig[] = "0123456789ABCDEF";
	char buf[16];
	int i;
	lg(k, k_len(k));
	for (i = 0; i < 8; i++) buf[i] = dig[(v >> ((7 - i) * 4)) & 0xF];
	buf[8] = 0;
	lg_s(buf);
}

/* ---------- detection ---------- */

#define CPK_SIZE_JP   0x0EE454B0u
#define CPK_SIZE_TOL  0x02000000u

static int is_cpk_path(const char *path)
{
	long sz;
	if (!path) return 0;
	if (k_contains(path, "P2PT_ALL")) return 1;
	if (k_contains(path, ".cpk") && k_contains(path, "pack")) return 1;
	if (k_contains(path, "sce_lbn")) {
		sz = parse_size_field(path);
		if (sz > 0) {
			unsigned long u = (unsigned long)sz;
			unsigned long d = u > CPK_SIZE_JP ? u - CPK_SIZE_JP : CPK_SIZE_JP - u;
			if (d <= CPK_SIZE_TOL && u != 0x0F1FE6A0ul) return 1;
		}
	}
	return 0;
}

/* ---------- hooks ---------- */

static int hook_user_open(const char *file, int flags, SceMode mode)
{
	int fd, i = 0;
	if (seen_count < 48) {
		seen_count++;
		lg_kv("OPEN  ", file);
	}
	if (is_cpk_path(file)) {
		fd = ((io_open_t)tramp_open)(CN_CPK, flags, mode);
		if (fd >= 0) { redirected++; lg_kv("REDIR ", file); return fd; }
		lg_kv("REDIR-FAIL ", file);
	}
	return ((io_open_t)tramp_open)(file, flags, mode);
}

static int hook_user_open_async(const char *file, int flags, SceMode mode)
{
	int fd;
	if (is_cpk_path(file)) {
		fd = ((io_open_t)tramp_open_a)(CN_CPK, flags, mode);
		if (fd >= 0) { redirected++; lg_kv("REDIRA ", file); return fd; }
	}
	return ((io_open_t)tramp_open_a)(file, flags, mode);
}

/* ---------- syscall table + inline hook ---------- */

static unsigned int cop0_read12(void)
{
	unsigned int v = 0;
	__asm__ __volatile__ ("cfc0 %0, $12\n\tnop" : "=r"(v));
	return v;
}

static void emit_jump(unsigned int *p, unsigned int dest)
{
	p[0] = 0x3C190000u | ((dest >> 16) & 0xFFFFu);   /* lui t9, hi   */
	p[1] = 0x37390000u | (dest & 0xFFFFu);           /* ori t9,t9,lo */
	p[2] = 0x03200008u;                              /* jr t9        */
	p[3] = 0x00000000u;                              /* nop          */
}

static void install_inline(unsigned int target, void *hook, unsigned int *tramp)
{
	unsigned int *t = (unsigned int *)target;
	int i;
	for (i = 0; i < 4; i++) tramp[i] = t[i];
	emit_jump(tramp + 4, target + 16);
	emit_jump(t, (unsigned int)hook);
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
}

static void patch_table(unsigned int target, void *hook, const char *tag)
{
	unsigned int base = cop0_read12();
	unsigned int *tbl;
	int i, found = -1;
	lg_hex(tag, base);
	if (base < 0x88000000u || base >= 0x88400000u) {
		lg_s("  cop0 ptr out of range");
		return;
	}
	tbl = (unsigned int *)(base + 0x10);
	for (i = 0; i < 0xFF4; i++) {
		if ((tbl[i] & 0x0FFFFFFFu) == (target & 0x0FFFFFFFu)) { found = i; break; }
	}
	if (found < 0) { lg_s("  not found in syscall table"); return; }
	lg_hex("  entry value ", tbl[found]);
	tbl[found] = (unsigned int)hook;
	lg_hex("  patched to  ", tbl[found]);
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;

	log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_TRUNC, 0777);
	if (log_fd < 0)
		log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	lg_s("=== P2CN patch v4 boot ===");

	real_user_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForUser", NID_sceIoOpen);
	real_kern_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	real_user_open_async = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForUser", NID_sceIoOpenAsync);
	lg_hex("user_open=", (unsigned int)real_user_open);
	lg_hex("user_open_async=", (unsigned int)real_user_open_async);

	if (real_user_open) {
		unsigned int *p = (unsigned int *)(unsigned int)real_user_open;
		lg_hex("orig[0]=", p[0]);
		lg_hex("orig[1]=", p[1]);
		lg_hex("orig[2]=", p[2]);
		lg_hex("orig[3]=", p[3]);

		sctrlHENPatchSyscall((unsigned int)real_user_open, (void *)hook_user_open);
		patch_table((unsigned int)real_user_open, (void *)hook_user_open, "cop0_read=");
		install_inline((unsigned int)real_user_open, (void *)hook_user_open, tramp_open);
		lg_s("inline hook installed (open)");
	}

	if (real_user_open_async) {
		sctrlHENPatchSyscall((unsigned int)real_user_open_async, (void *)hook_user_open_async);
		patch_table((unsigned int)real_user_open_async, (void *)hook_user_open_async, "cop0_read_a=");
		install_inline((unsigned int)real_user_open_async, (void *)hook_user_open_async, tramp_open_a);
		lg_s("inline hook installed (open_async)");
	}

	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_hex("STOP redirects=", (unsigned int)redirected);
	lg_hex("STOP opens=", (unsigned int)seen_count);
	sceIoClose(log_fd);
	return 0;
}
