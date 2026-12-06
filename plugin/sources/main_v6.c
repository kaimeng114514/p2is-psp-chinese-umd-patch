/*
 * P2CN Patch v6 - LayeredFS-style file redirection for Persona 2: Innocent Sin (PSP)
 *
 * v5 result: the inline hook of 0x88052ED0 (IoFileMgrFor*::sceIoOpen) works and
 * catches kernel-mode opens (plugin loader), but the *game* (user mode) never
 * reaches it -> user-mode sceIoOpen must be dispatched through a different
 * kernel function via the syscall table.
 *
 * v6 therefore locates the kernel syscall table by scanning kernel RAM for the
 * long run of pointers into kernel text, then:
 *  - patches every entry pointing at sceIoOpen / sceIoOpenAsync to our hooks
 *  - builds trampolines from each entry's original target
 *  - keeps the v5 inline hook for direct (kernel) callers
 * Everything is logged, including the table address, entry index and the
 * original 4 instructions of each hooked function.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 6);
PSP_MAIN_THREAD_ATTR(0);

#define NID_sceIoOpen       0x109F50BC
#define NID_sceIoOpenAsync  0x89AA9906

extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);
extern void sctrlHENPatchSyscall(unsigned int addr, void *newaddr);
extern void sceKernelDcacheWritebackAll(void);
extern void sceKernelIcacheInvalidateAll(void);

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);

static io_open_t real_user_open;
static io_open_t real_user_open_async;

#define CN_CPK   "ms0:/P2CN/P2PT_ALL.cpk"
#define LOGFILE  "ms0:/P2CN/p2cn.log"

static int log_fd = -1;
static int log_budget = 8000;
static int seen_count;
static int redirected;

/* trampolines: 4 copied instructions + jump back to target+16 */
static unsigned int tramp_open[8]    __attribute__((aligned(16)));
static unsigned int tramp_open_a[8]  __attribute__((aligned(16)));
static unsigned int tramp_sys[8]     __attribute__((aligned(16)));
static unsigned int tramp_sys_a[8]   __attribute__((aligned(16)));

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
	int fd;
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

static int hook_sys_open(const char *file, int flags, SceMode mode)
{
	int fd;
	if (is_cpk_path(file)) {
		fd = ((io_open_t)tramp_sys)(CN_CPK, flags, mode);
		if (fd >= 0) { redirected++; lg_kv("REDIRS ", file); return fd; }
		lg_kv("REDIRS-FAIL ", file);
	}
	return ((io_open_t)tramp_sys)(file, flags, mode);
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

static int hook_sys_open_async(const char *file, int flags, SceMode mode)
{
	int fd;
	if (is_cpk_path(file)) {
		fd = ((io_open_t)tramp_sys_a)(CN_CPK, flags, mode);
		if (fd >= 0) { redirected++; lg_kv("REDIRSA ", file); return fd; }
	}
	return ((io_open_t)tramp_sys_a)(file, flags, mode);
}

/* ---------- code patching ---------- */

static void emit_jump(unsigned int *p, unsigned int dest)
{
	p[0] = 0x3C190000u | ((dest >> 16) & 0xFFFFu);
	p[1] = 0x37390000u | (dest & 0xFFFFu);
	p[2] = 0x03200008u;
	p[3] = 0x00000000u;
}

static void make_tramp(unsigned int target, unsigned int *tramp)
{
	unsigned int *t = (unsigned int *)target;
	int i;
	for (i = 0; i < 4; i++) tramp[i] = t[i];
	emit_jump(tramp + 4, target + 16);
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
}

static void install_inline(unsigned int target, void *hook, unsigned int *tramp)
{
	make_tramp(target, tramp);
	emit_jump((unsigned int *)target, (unsigned int)hook);
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
}

/* ---------- syscall table discovery ---------- */

#define SCAN_START 0x88000000u
#define SCAN_END   0x88300000u

static unsigned int find_syscall_table(void)
{
	unsigned int *p = (unsigned int *)SCAN_START;
	unsigned int n = (SCAN_END - SCAN_START) / 4;
	unsigned int i, run = 0, run_start = 0, best_start = 0, best_len = 0;

	for (i = 0; i < n; i++) {
		unsigned int v = p[i];
		if (v >= 0x88000000u && v < 0x88400000u) {
			if (run == 0) run_start = i;
			run++;
		} else {
			if (run > best_len) { best_len = run; best_start = run_start; }
			run = 0;
		}
	}
	if (run > best_len) { best_len = run; best_start = run_start; }

	lg_hex("scan best_len=", best_len);
	if (best_len < 0x100) return 0;
	return SCAN_START + best_start * 4;
}

static int patch_table_entry(unsigned int table, unsigned int target,
			     void *hook, unsigned int *tramp_slot, const char *tag)
{
	unsigned int *tbl = (unsigned int *)table;
	int i, hits = 0;
	for (i = 0; i < 0xFF4; i++) {
		if ((tbl[i] & 0x0FFFFFFFu) == (target & 0x0FFFFFFFu)) {
			hits++;
			if (hits == 1) {
				lg_hex(tag, (unsigned int)i);
				lg_hex("  orig target=", tbl[i]);
				make_tramp(tbl[i], tramp_slot);
				tbl[i] = (unsigned int)hook;
				lg_hex("  now=", tbl[i]);
			}
		}
	}
	lg_hex("  hits=", (unsigned int)hits);
	return hits;
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	unsigned int table;

	(void)args; (void)argp;

	log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_TRUNC, 0777);
	if (log_fd < 0)
		log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	lg_s("=== P2CN patch v6 boot ===");

	real_user_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForUser", NID_sceIoOpen);
	real_user_open_async = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForUser", NID_sceIoOpenAsync);
	lg_hex("user_open=", (unsigned int)real_user_open);
	lg_hex("user_open_async=", (unsigned int)real_user_open_async);

	/* v5 style inline hook (kernel callers) */
	if (real_user_open) {
		unsigned int *p = (unsigned int *)(unsigned int)real_user_open;
		lg_hex("orig[0]=", p[0]);
		install_inline((unsigned int)real_user_open, (void *)hook_user_open, tramp_open);
		lg_s("inline hook open installed");
	}
	if (real_user_open_async) {
		install_inline((unsigned int)real_user_open_async, (void *)hook_user_open_async, tramp_open_a);
		lg_s("inline hook open_async installed");
	}

	/* find the syscall table and patch the syscall entry as well */
	table = find_syscall_table();
	lg_hex("syscall_table=", table);
	if (table) {
		unsigned int *tbl = (unsigned int *)table;
		int i, dumped = 0;
		/* diagnostic: which syscall slots hold IO-manager functions? */
		for (i = 0; i < 0xFF4 && dumped < 24; i++) {
			unsigned int v = tbl[i];
			if (v >= 0x88050000u && v < 0x88060000u) {
				lg_hex("  io slot ", (unsigned int)i);
				lg_hex("    -> ", v);
				dumped++;
			}
		}
		if (real_user_open) {
			patch_table_entry(table, (unsigned int)real_user_open,
					  (void *)hook_sys_open, tramp_sys, "open idx=");
		}
		if (real_user_open_async) {
			patch_table_entry(table, (unsigned int)real_user_open_async,
					  (void *)hook_sys_open_async, tramp_sys_a, "async idx=");
		}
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
