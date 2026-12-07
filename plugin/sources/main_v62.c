/*
 * P2CN Patch v62 - instrumented syscall hooks for sceIoOpen/sceIoOpenAsync.
 * Logs the first N paths so we can tell whether the hook is invoked at all,
 * whether the game uses the async variant for the CPK, and whether the
 * P2PT_ALL match works.
 */
#include <pspkernel.h>
#include <pspiofilemgr.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 62);
PSP_MAIN_THREAD_ATTR(0);

#define LOGFILE   "ms0:/P2CN/p2cn.log"
#define CN_CPK    "ms0:/P2CN/P2PT_ALL.cpk"
#define NID_IOOPEN      0x109F50BC
#define NID_IOOPENASYNC 0x89AA9906

extern void *sctrlHENFindFunction(char *mod, char *lib, unsigned int nid);
extern void sctrlHENPatchSyscall(void *addr, void *newaddr);

static int (*orig_sceIoOpen)(const char *path, int flags, int mode);
static int (*orig_sceIoOpenAsync)(const char *path, int flags, int mode);
static int busy;
static int calls;

static void raw_write(const char *s, int len)
{
	int fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	if (fd >= 0) { sceIoWrite(fd, s, len); sceIoClose(fd); }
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
static void lg_text(const char *k, const char *v, int maxlen)
{
	char b[80];
	int i, n = 0;
	if (!v) return;
	while (k && k[n]) n++;
	raw_write(k, n);
	for (i = 0; i < maxlen - 1 && v[i]; i++) { char c = v[i]; b[i] = (c >= 32 && c < 127) ? c : '.'; }
	b[i] = 0;
	raw_write(b, i);
	raw_write("\r\n", 2);
}
static int is_cpk_path(const char *path)
{
	int i;
	if (!path) return 0;
	if ((unsigned int)path < 0x08800000u || (unsigned int)path >= 0x0A000000u) return 0;
	for (i = 0; path[i] && i < 120; i++) {
		if (path[i] == 'P' && path[i+1] == '2' && path[i+2] == 'P' && path[i+3] == 'T' &&
		    path[i+4] == '_' && path[i+5] == 'A' && path[i+6] == 'L' && path[i+7] == 'L')
			return 1;
	}
	return 0;
}
static void trace(const char *tag, const char *path)
{
	if (busy) return;
	busy = 1;
	lg_text(tag, path, 48);
	busy = 0;
}
static int hook_sceIoOpen(const char *path, int flags, int mode)
{
	calls++;
	if (calls <= 20) trace("IO ", path);
	if (is_cpk_path(path)) { trace("HIT ", path); path = CN_CPK; }
	return orig_sceIoOpen(path, flags, mode);
}
static int hook_sceIoOpenAsync(const char *path, int flags, int mode)
{
	if (is_cpk_path(path)) { trace("HITA", path); path = CN_CPK; }
	return orig_sceIoOpenAsync(path, flags, mode);
}

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_s("=== P2CN patch v62 (hooked io) ===");
	orig_sceIoOpen = (void *)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_IOOPEN);
	lg_hex("iopn=", (unsigned int)orig_sceIoOpen);
	orig_sceIoOpenAsync = (void *)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_IOOPENASYNC);
	lg_hex("iopna=", (unsigned int)orig_sceIoOpenAsync);
	if (orig_sceIoOpen) sctrlHENPatchSyscall((void *)orig_sceIoOpen, (void *)hook_sceIoOpen);
	if (orig_sceIoOpenAsync) sctrlHENPatchSyscall((void *)orig_sceIoOpenAsync, (void *)hook_sceIoOpenAsync);
	lg_s("hooked");
	lg_s("ready");
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_hex("stop calls=", (unsigned int)calls);
	lg_s("stopped");
	return 0;
}
