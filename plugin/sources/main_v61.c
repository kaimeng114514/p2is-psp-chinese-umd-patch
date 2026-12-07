/*
 * P2CN Patch v61 - kernel syscall hook for sceIoOpen.
 *
 * sctrlHENPatchSyscall() replaces the IoFileMgrForKernel sceIoOpen syscall
 * implementation globally as soon as this kernel plugin starts, so the
 * redirect is active before the game opens P2PT_ALL.cpk at boot (the import
 * stub patch was always overwritten by the module loader, and kernel thread
 * creation failed with SCE_KERNEL_ERROR_ILLEGAL_ATTR).
 */
#include <pspkernel.h>
#include <pspiofilemgr.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 61);
PSP_MAIN_THREAD_ATTR(0);

#define LOGFILE   "ms0:/P2CN/p2cn.log"
#define CN_CPK    "ms0:/P2CN/P2PT_ALL.cpk"
#define NID_IOOPEN 0x109F50BC

extern void *sctrlHENFindFunction(char *mod, char *lib, unsigned int nid);
extern void sctrlHENPatchSyscall(void *addr, void *newaddr);

static int (*orig_sceIoOpen)(const char *path, int flags, int mode);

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

static int hook_sceIoOpen(const char *path, int flags, int mode)
{
	if (is_cpk_path(path)) {
		lg_s("REDIR");
		path = CN_CPK;
	}
	return orig_sceIoOpen(path, flags, mode);
}

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_s("=== P2CN patch v61 (syscall hook) ===");
	orig_sceIoOpen = (void *)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_IOOPEN);
	lg_hex("iopn=", (unsigned int)orig_sceIoOpen);
	if (!orig_sceIoOpen) {
		orig_sceIoOpen = (void *)sctrlHENFindFunction("sceIoFileManager", "IoFileMgrForKernel", NID_IOOPEN);
		lg_hex("iopn2=", (unsigned int)orig_sceIoOpen);
	}
	if (!orig_sceIoOpen) {
		lg_s("sceIoOpen not found");
		return 1;
	}
	sctrlHENPatchSyscall((void *)orig_sceIoOpen, (void *)hook_sceIoOpen);
	lg_s("hooked");
	lg_s("ready");
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_s("stopped");
	return 0;
}
