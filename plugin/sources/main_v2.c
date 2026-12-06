/*
 * P2CN Patch v2 - LayeredFS-style file redirection for Persona 2: Innocent Sin (PSP)
 *
 * Design goals for v2:
 *  - only import symbols that are confirmed to exist on the target CFW
 *    (IoFileMgrForKernel: sceIoOpen/sceIoWrite/sceIoClose,
 *     SystemCtrlForKernel: sctrlHENFindFunction)
 *  - resolve sctrlHENPatchSyscall at runtime through sctrlHENFindFunction,
 *    trying every known NID, so a missing export can never stop the module
 *    from loading
 *  - log *before* anything else can fail, using a plain sceIoOpen syscall
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 2);
PSP_MAIN_THREAD_ATTR(0);

#define NID_sceIoOpen       0x109F50BC
#define NID_sceIoOpenAsync  0x89AA9906

extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);
typedef void (*patchsys_t)(unsigned int addr, void *newaddr);

static io_open_t real_open;
static io_open_t real_open_async;
static patchsys_t real_patchsys;

#define CN_CPK   "ms0:/P2CN/P2PT_ALL.cpk"
#define LOGFILE  "ms0:/P2CN/p2cn.log"

static int log_budget;
static int log_fd = -1;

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

/* find "_size0x" and decode the number that follows; returns -1 if absent */
static long parse_size_field(const char *s)
{
	int i;
	long v = 0;
	int digits = 0;
	if (!s) return -1;
	for (i = 0; s[i]; i++) {
		if (s[i] == '_' && k_contains(s + i, "_size0x")) {
			int j = i + 7;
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

/* ---------- raw logging (works even if everything else failed) ---------- */

static void log_write(const char *s, int len)
{
	if (len <= 0) return;
	if (log_fd < 0) return;
	if (log_budget <= 0) return;
	if (len > log_budget) len = log_budget;
	log_budget -= len;
	sceIoWrite(log_fd, s, len);
}

static void log_str(const char *s)
{
	int n = k_len(s);
	if (n) {
		log_write(s, n);
		log_write("\r\n", 2);
	}
}

static void log_kv(const char *k, const char *v)
{
	log_write(k, k_len(k));
	log_str(v ? v : "(null)");
}

static void log_hex(const char *k, unsigned int v)
{
	static const char digits[] = "0123456789ABCDEF";
	char buf[16];
	int i;
	log_write(k, k_len(k));
	for (i = 0; i < 8; i++) buf[i] = digits[(v >> ((7 - i) * 4)) & 0xF];
	buf[8] = 0;
	log_str(buf);
}

static void log_dec(const char *k, int v)
{
	char buf[16];
	int n = 0, i;
	char tmp[16];
	if (v < 0) { log_write("-", 1); v = -v; }
	do { tmp[n++] = (char)('0' + (v % 10)); v /= 10; } while (v);
	for (i = 0; i < n; i++) buf[i] = tmp[n - 1 - i];
	buf[n] = 0;
	log_str(buf);
}

/* ---------- detection ---------- */

#define CPK_SIZE_JP   0x0EE454B0u   /* 249,856,176 - JP 1.01 P2PT_ALL.cpk */
#define CPK_SIZE_TOL  0x02000000u   /* accept anything within 32 MB */

static int is_cpk_path(const char *path)
{
	long sz;
	if (!path) return 0;
	if (k_contains(path, "P2PT_ALL")) return 1;
	/* raw LBA form: disc0:/sce_lbn0x..._size0x<size> */
	if (k_contains(path, "sce_lbn")) {
		sz = parse_size_field(path);
		if (sz > 0) {
			unsigned long d = (unsigned long)sz > CPK_SIZE_JP
				? (unsigned long)sz - CPK_SIZE_JP : CPK_SIZE_JP - (unsigned long)sz;
			/* only accept sizes that are clearly the big data pack, not I020.DAT */
			if (d <= CPK_SIZE_TOL && (unsigned long)sz != 0x0F1FE6A0ul) return 1;
		}
	}
	return 0;
}

/* ---------- hooks ---------- */

static int hook_open(const char *file, int flags, SceMode mode)
{
	int fd;
	if (is_cpk_path(file)) {
		fd = real_open(CN_CPK, flags, mode);
		log_kv("REDIR ", file);
		if (fd >= 0) return fd;
		log_hex("REDIR-FAIL fd=", (unsigned int)fd);
	}
	if (k_contains(file, "disc0:") || k_contains(file, "sce_lbn"))
		log_kv("OPEN  ", file);
	return real_open(file, flags, mode);
}

static int hook_open_async(const char *file, int flags, SceMode mode)
{
	int fd;
	if (is_cpk_path(file)) {
		fd = real_open_async(CN_CPK, flags, mode);
		log_kv("REDIRA ", file);
		if (fd >= 0) return fd;
	}
	return real_open_async(file, flags, mode);
}

/* ---------- runtime resolution of the CFW syscall patcher ---------- */

static patchsys_t resolve_patchsys(void)
{
	static const char *mods[] = { "systemctrl", "SystemCtrlForKernel", "SystemCtrl", "cfw" };
	static const unsigned int nids[] = { 0xF988C1DCu, 0x826668E9u, 0x02BFCB5Fu };
	int i, j;
	for (i = 0; i < (int)(sizeof(mods) / sizeof(mods[0])); i++) {
		for (j = 0; j < (int)(sizeof(nids) / sizeof(nids[0])); j++) {
			unsigned int p = sctrlHENFindFunction(mods[i], "SystemCtrlForKernel", nids[j]);
			if (p) {
				log_kv("PATCHSYS via ", mods[i]);
				log_hex("  nid=0x", nids[j]);
				return (patchsys_t)p;
			}
		}
	}
	return 0;
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;

	/* open the log first, with the plain syscall (nothing is hooked yet) */
	log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_TRUNC, 0777);
	log_budget = 2000;
	if (log_fd < 0) {
		log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
		log_budget = 2000;
	}
	log_str("=== P2CN patch v2 boot ===");

	real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	real_open_async = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpenAsync);
	log_hex("real_open=", (unsigned int)real_open);
	log_hex("real_open_async=", (unsigned int)real_open_async);

	real_patchsys = resolve_patchsys();
	log_hex("patchsys=", (unsigned int)real_patchsys);

	if (real_patchsys && real_open) {
		real_patchsys((unsigned int)real_open, (void *)hook_open);
		log_str("HOOK sceIoOpen patched");
	} else {
		log_str("HOOK-FAIL sceIoOpen");
	}
	if (real_patchsys && real_open_async) {
		real_patchsys((unsigned int)real_open_async, (void *)hook_open_async);
		log_str("HOOK sceIoOpenAsync patched");
	} else {
		log_str("HOOK-FAIL sceIoOpenAsync");
	}

	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	return 0;
}
