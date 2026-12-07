/*
 * P2CN Patch v63 - own syscall-table patch with diagnostics.
 *
 * Reads the syscall table pointer from COP0 $12 (same source ARK-4 uses),
 * scans it for the IoFileMgrForKernel sceIoOpen pointer, reports the number
 * of matches, and installs the redirect hook. Also logs the syscall number
 * returned by sceKernelQuerySystemCall for cross-checking.
 */
#include <pspkernel.h>
#include <pspiofilemgr.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 63);
PSP_MAIN_THREAD_ATTR(0);

#define LOGFILE   "ms0:/P2CN/p2cn.log"
#define CN_CPK    "ms0:/P2CN/P2PT_ALL.cpk"
#define NID_IOOPEN 0x109F50BC

extern void *sctrlHENFindFunction(char *mod, char *lib, unsigned int nid);
extern void sctrlHENPatchSyscall(void *addr, void *newaddr);
extern int sceKernelQuerySystemCall(void *func);

static int (*orig_sceIoOpen)(const char *path, int flags, int mode);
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
	if (calls <= 12) trace("IO ", path);
	if (is_cpk_path(path)) { trace("HIT ", path); path = CN_CPK; }
	return orig_sceIoOpen(path, flags, mode);
}

static unsigned int *get_systable(void)
{
	unsigned int t = 0;
	/* cfc0 $v0,$12 encoded by hand: binutils rejects cfc0 for -march=mips32 */
	__asm__ volatile(".set push\n.word 0x40426000\nsw $2, %0\n.set pop" : "=m"(t) :: "$2");
	if (t < 0x88000000u || t >= 0x88400000u) return 0;
	return (unsigned int *)t;
}

static int patch_table(void *fn, void *newfn)
{
	unsigned int *st = get_systable();
	int i, n = 0;
	if (!st) return -1;
	lg_hex("systbl=", (unsigned int)st);
	lg_hex("entry0=", st[4]);
	st += 4;
	for (i = 0; i < 0xFF4; i++) {
		if ((st[i] & 0x0FFFFFFFu) == (((unsigned int)fn) & 0x0FFFFFFFu)) {
			st[i] = (unsigned int)newfn;
			n++;
		}
	}
	return n;
}

int module_start(SceSize args, void *argp)
{
	int q, n;
	(void)args; (void)argp;
	lg_s("=== P2CN patch v63 (own syspatch) ===");
	orig_sceIoOpen = (void *)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_IOOPEN);
	lg_hex("iopn=", (unsigned int)orig_sceIoOpen);
	q = sceKernelQuerySystemCall((void *)orig_sceIoOpen);
	lg_hex("sysno=", (unsigned int)q);
	n = patch_table((void *)orig_sceIoOpen, (void *)hook_sceIoOpen);
	lg_hex("matches=", (unsigned int)n);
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
