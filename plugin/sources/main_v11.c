/*
 * P2CN Patch v11 - diagnostics: where does user-mode sceIoOpen dispatch to?
 *
 * Facts so far on 6.60 PRO-B10:
 *   - inline hook of the kernel export 0x88052ED0 works (kernel callers hit it)
 *   - the game (user mode) never reaches it -> the syscall table entry for
 *     sceIoOpen must be a different address
 *   - sctrlHENPatchSyscall() has no visible effect
 * v11 scans kernel RAM for pointers into the neighbourhood of sceIoOpen /
 * sceIoOpenAsync and logs every hit together with its own address.  That shows
 * us the real syscall table (or, at least, every structure that references the
 * IO functions) so the next build can patch the right slot.
 * Read-only: nothing is modified.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 11);
PSP_MAIN_THREAD_ATTR(0);

#define NID_sceIoOpen       0x109F50BC
#define NID_sceIoOpenAsync  0x89AA9906

extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);

#define LOGFILE "ms0:/P2CN/p2cn.log"

#define LO      0x88052D00u
#define HI      0x88053100u
#define LO_USER 0x08052D00u
#define HI_USER 0x08053100u

#define KSCAN_START 0x88000000u
#define KSCAN_END   0x88300000u

static io_open_t real_open, real_open_async;

/* ---------- logging: one open/write/close per line so a crash keeps it ---------- */

static void raw_write(const char *s, int len)
{
	int fd;
	if (len <= 0) return;
	fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	if (fd >= 0) {
		sceIoWrite(fd, s, len);
		sceIoClose(fd);
	}
}

static void lg(const char *s)
{
	int n = 0;
	while (s && s[n]) n++;
	raw_write(s, n);
	raw_write("\r\n", 2);
}

static void lg_hex(const char *k, unsigned int v)
{
	static const char dig[] = "0123456789ABCDEF";
	char buf[16];
	int i;
	lg(k);
	for (i = 0; i < 8; i++) buf[i] = dig[(v >> ((7 - i) * 4)) & 0xF];
	buf[8] = 0;
	lg(buf);
}

static void lg_pair(unsigned int where, unsigned int value)
{
	static const char dig[] = "0123456789ABCDEF";
	char buf[32];
	int i;
	for (i = 0; i < 8; i++) buf[i] = dig[(where >> ((7 - i) * 4)) & 0xF];
	buf[8] = ' ';
	buf[9] = '-';
	buf[10] = '>';
	buf[11] = ' ';
	for (i = 0; i < 8; i++) buf[12 + i] = dig[(value >> ((7 - i) * 4)) & 0xF];
	buf[20] = 0;
	lg(buf);
}

/* ---------- scan ---------- */

static int scan_kernel(void)
{
	unsigned int *p;
	unsigned int a;
	int hits = 0;

	/* exact address of the kernel exports */
	for (a = KSCAN_START; a < KSCAN_END; a += 4) {
		unsigned int v = *(unsigned int *)a;
		if (v == (unsigned int)real_open || v == (unsigned int)real_open_async) {
			hits++;
			if (hits <= 24) {
				lg_pair(a, v);
				lg(v == (unsigned int)real_open ? "   (== sceIoOpen)" : "   (== sceIoOpenAsync)");
			}
		}
	}
	return hits;
}

static int scan_window(void)
{
	unsigned int *p;
	unsigned int a;
	int hits = 0;

	for (a = KSCAN_START; a < KSCAN_END; a += 4) {
		unsigned int v = *(unsigned int *)a;
		if ((v >= LO && v < HI && v != (unsigned int)real_open && v != (unsigned int)real_open_async) ||
		    (v >= LO_USER && v < HI_USER)) {
			hits++;
			if (hits <= 40) lg_pair(a, v);
		}
	}
	return hits;
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	int h1, h2;

	(void)args; (void)argp;

	raw_write("=== P2CN v11 scan ===\r\n", 22);

	real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	real_open_async = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpenAsync);

	lg_hex("sceIoOpen      = ", (unsigned int)real_open);
	lg_hex("sceIoOpenAsync = ", (unsigned int)real_open_async);
	lg("-- exact pointer hits (address -> value) --");
	h1 = scan_kernel();
	lg_hex("exact hits = ", (unsigned int)h1);
	lg("-- pointers into IO neighbourhood --");
	h2 = scan_window();
	lg_hex("window hits = ", (unsigned int)h2);
	lg("-- done --");

	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	return 0;
}
