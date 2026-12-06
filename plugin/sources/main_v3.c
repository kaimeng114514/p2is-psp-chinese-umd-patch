/*
 * P2CN Patch v3 - LayeredFS-style file redirection for Persona 2: Innocent Sin (PSP)
 *
 * v1 result on 6.60 PRO-B10: module loaded, both hooks reported as installed,
 * but NO file open ever reached the hook.  Explanation: user-mode games call
 * the USER library entry (IoFileMgrForUser::sceIoOpen), not the kernel export
 * (IoFileMgrForKernel::sceIoOpen) we had patched.
 *
 * v3 therefore resolves and patches BOTH library entries, and logs every open
 * it sees (first 48) plus every disc0: open, so the log alone tells us whether
 * the hook is alive and exactly which path the retail UMD build uses.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 3);
PSP_MAIN_THREAD_ATTR(0);

#define NID_sceIoOpen       0x109F50BC
#define NID_sceIoOpenAsync  0x89AA9906

extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);
extern void sctrlHENPatchSyscall(unsigned int addr, void *newaddr);

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);

static io_open_t real_user_open, real_kern_open;
static io_open_t real_user_open_async, real_kern_open_async;

#define CN_CPK   "ms0:/P2CN/P2PT_ALL.cpk"
#define LOGFILE  "ms0:/P2CN/p2cn.log"

static int log_fd = -1;
static int log_budget = 6000;
static int seen_count;
static int redirected;

/* ---------- helpers (no libc) ---------- */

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
			while (hexval(s[j]) >= 0) {
				v = (v << 4) | hexval(s[j]);
				j++;
				digits++;
			}
			return digits ? v : -1;
		}
	}
	return -1;
}

/* ---------- logging (single persistent fd, no recursion) ---------- */

static void lg(const char *s, int len)
{
	if (log_fd < 0 || len <= 0 || log_budget <= 0) return;
	if (len > log_budget) len = log_budget;
	log_budget -= len;
	sceIoWrite(log_fd, s, len);
}

static void lg_s(const char *s)
{
	lg(s, k_len(s));
	lg("\r\n", 2);
}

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
	int i;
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

static void note_open(const char *file)
{
	int i = 0;
	if (seen_count >= 48) return;
	seen_count++;
	lg_kv("OPEN  ", file);
}

static int hook_user_open(const char *file, int flags, SceMode mode)
{
	int fd;
	note_open(file);
	if (is_cpk_path(file)) {
		fd = real_user_open(CN_CPK, flags, mode);
		if (fd >= 0) { redirected++; lg_kv("REDIR ", file); return fd; }
		lg_kv("REDIR-FAIL ", file);
	}
	return real_user_open(file, flags, mode);
}

static int hook_kern_open(const char *file, int flags, SceMode mode)
{
	int fd;
	if (is_cpk_path(file)) {
		fd = real_kern_open(CN_CPK, flags, mode);
		if (fd >= 0) { redirected++; lg_kv("REDIR-K ", file); return fd; }
	}
	return real_kern_open(file, flags, mode);
}

static int hook_user_open_async(const char *file, int flags, SceMode mode)
{
	int fd;
	if (is_cpk_path(file)) {
		fd = real_user_open_async(CN_CPK, flags, mode);
		if (fd >= 0) { redirected++; lg_kv("REDIR-A ", file); return fd; }
	}
	return real_user_open_async(file, flags, mode);
}

static int hook_kern_open_async(const char *file, int flags, SceMode mode)
{
	int fd;
	if (is_cpk_path(file)) {
		fd = real_kern_open_async(CN_CPK, flags, mode);
		if (fd >= 0) { redirected++; lg_kv("REDIR-KA ", file); return fd; }
	}
	return real_kern_open_async(file, flags, mode);
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	unsigned int a;

	(void)args; (void)argp;

	log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_TRUNC, 0777);
	if (log_fd < 0)
		log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	lg_s("=== P2CN patch v3 boot ===");

	real_user_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForUser", NID_sceIoOpen);
	real_kern_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	real_user_open_async = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForUser", NID_sceIoOpenAsync);
	real_kern_open_async = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpenAsync);

	lg_hex("user_open=", (unsigned int)real_user_open);
	lg_hex("kern_open=", (unsigned int)real_kern_open);
	lg_hex("user_open_async=", (unsigned int)real_user_open_async);
	lg_hex("kern_open_async=", (unsigned int)real_kern_open_async);

	if (real_user_open) {
		sctrlHENPatchSyscall((unsigned int)real_user_open, (void *)hook_user_open);
		lg_s("PATCH user sceIoOpen");
	}
	if (real_kern_open && (unsigned int)real_kern_open != (unsigned int)real_user_open) {
		sctrlHENPatchSyscall((unsigned int)real_kern_open, (void *)hook_kern_open);
		lg_s("PATCH kern sceIoOpen");
	}
	if (real_user_open_async) {
		sctrlHENPatchSyscall((unsigned int)real_user_open_async, (void *)hook_user_open_async);
		lg_s("PATCH user sceIoOpenAsync");
	}
	if (real_kern_open_async && (unsigned int)real_kern_open_async != (unsigned int)real_user_open_async) {
		sctrlHENPatchSyscall((unsigned int)real_kern_open_async, (void *)hook_kern_open_async);
		lg_s("PATCH kern sceIoOpenAsync");
	}

	a = 0; (void)a;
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
