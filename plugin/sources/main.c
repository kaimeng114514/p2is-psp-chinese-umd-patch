/*
 * P2CN Patch - LayeredFS-style file redirection for Persona 2: Innocent Sin (PSP)
 *
 * Hooks sceIoOpen / sceIoOpenAsync (kernel syscalls).
 * When the game opens P2PT_ALL.cpk from the UMD (disc0:), the open is
 * transparently redirected to ms0:/P2CN/P2PT_ALL.cpk.
 * Every disc0: open is logged to ms0:/P2CN/p2cn.log so we can discover the
 * exact access pattern of the retail UMD build.
 *
 * Build: pspsdk headers + generic mipsel gcc, see build.sh.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 1);
PSP_MAIN_THREAD_ATTR(0);

#define NID_sceIoOpen       0x109F50BC
#define NID_sceIoOpenAsync  0x89AA9906

extern void sctrlHENPatchSyscall(unsigned int addr, void *newaddr);
extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);

static io_open_t real_open;
static io_open_t real_open_async;

#define CN_CPK   "ms0:/P2CN/P2PT_ALL.cpk"
#define LOGFILE  "ms0:/P2CN/p2cn.log"

static int log_count;

/* ---------- tiny libc-free helpers ---------- */

static char lowc(char c)
{
	if (c >= 'A' && c <= 'Z') return (char)(c - 'A' + 'a');
	return c;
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

/* copy src into dst (cap bytes incl. NUL), return bytes written */
static int k_strcpy_n(char *dst, int cap, const char *src)
{
	int n = 0;
	if (cap <= 0) return 0;
	while (src && *src && n < cap - 1) dst[n++] = *src++;
	dst[n] = 0;
	return n;
}

/* ---------- logging ---------- */

static void log_line(const char *prefix, const char *text)
{
	char buf[300];
	int n = 0;
	int fd;

	if (!real_open) return;
	if (log_count >= 200) return;
	log_count++;

	n += k_strcpy_n(buf + n, 40, prefix);
	n += k_strcpy_n(buf + n, (int)sizeof(buf) - n - 3, text ? text : "(null)");
	buf[n++] = '\r';
	buf[n++] = '\n';
	buf[n] = 0;

	fd = real_open(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	if (fd >= 0) {
		sceIoWrite(fd, buf, n);
		sceIoClose(fd);
	}
}

/* ---------- detection ---------- */

static int is_cpk_path(const char *path)
{
	if (!path) return 0;
	/* ISO9660 name form: disc0:/PSP_GAME/USRDIR/pack/P2PT_ALL.cpk */
	if (k_contains(path, "P2PT_ALL")) return 1;
	/* raw LBA form used by the retail build's compiled-in file table:
	 *   disc0:/sce_lbn0x..._size0x<size of P2PT_ALL.cpk>
	 * JP 1.01 size = 0xEE454B0 (249,856,176 bytes) */
	if (k_contains(path, "sce_lbn") && k_contains(path, "_size0xee454b0")) return 1;
	return 0;
}

/* ---------- hooks ---------- */

static int hook_open(const char *file, int flags, SceMode mode)
{
	if (is_cpk_path(file)) {
		int fd = real_open(CN_CPK, flags, mode);
		if (fd >= 0) {
			log_line("REDIR ", file);
			return fd;
		}
		log_line("REDIR-FAIL ", file);
	}
	if (k_contains(file, "disc0:") || k_contains(file, "sce_lbn"))
		log_line("OPEN ", file);
	return real_open(file, flags, mode);
}

static int hook_open_async(const char *file, int flags, SceMode mode)
{
	if (is_cpk_path(file)) {
		int fd = real_open_async(CN_CPK, flags, mode);
		if (fd >= 0) {
			log_line("REDIR-ASYNC ", file);
			return fd;
		}
		log_line("REDIR-ASYNC-FAIL ", file);
	}
	return real_open_async(file, flags, mode);
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;

	real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	real_open_async = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpenAsync);

	log_count = 0;
	log_line("BOOT ", "P2CN patch module_start");

	if (real_open) {
		sctrlHENPatchSyscall((unsigned int)real_open, (void *)hook_open);
		log_line("HOOK ", "sceIoOpen patched");
	} else {
		log_line("HOOK-FAIL ", "sceIoOpen not found");
	}
	if (real_open_async) {
		sctrlHENPatchSyscall((unsigned int)real_open_async, (void *)hook_open_async);
		log_line("HOOK ", "sceIoOpenAsync patched");
	} else {
		log_line("HOOK-FAIL ", "sceIoOpenAsync not found");
	}

	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	return 0;
}
