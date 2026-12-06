/*
 * P2CN Patch v8 - probe build
 *
 * Question to answer: does an inline hook on a kernel export catch USER-mode
 * (syscall) calls at all?
 *   probe 1: sceCtrlPeekBufferPositive / sceCtrlReadBufferPositive - the game
 *            polls the pad every frame, so these must fire if the mechanism works
 *   probe 2: sceIoOpen / sceIoOpenAsync - count + log disc0 paths
 * A ticker thread dumps the counters every 3 seconds so the log shows what
 * actually happened while the game was running.
 * The v7 string patch is kept (it is harmless and already verified).
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspctrl.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 8);
PSP_MAIN_THREAD_ATTR(0);

#define NID_sceIoOpen        0x109F50BC
#define NID_sceIoOpenAsync   0x89AA9906
#define NID_sceCtrlPeek      0x3A622550
#define NID_sceCtrlRead      0x1F803938

extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);
extern void sceKernelDcacheWritebackAll(void);
extern void sceKernelIcacheInvalidateAll(void);

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);
typedef int (*ctrl_t)(SceCtrlData *pad, int count);

#define CN_CPK   "ms0:/P2CN/P2PT_ALL.cpk"
#define LOGFILE  "ms0:/P2CN/p2cn.log"

#define SCAN_START 0x08800000u
#define SCAN_END   0x09A00000u

static int log_fd = -1;
static int log_budget = 20000;
static int open_calls, ctrl_calls, redirected, patched_count, found_count;

static io_open_t real_open, real_open_async;
static ctrl_t real_ctrl_peek, real_ctrl_read;

static unsigned int tramp_open[8]    __attribute__((aligned(16)));
static unsigned int tramp_open_a[8]  __attribute__((aligned(16)));
static unsigned int tramp_peek[8]    __attribute__((aligned(16)));
static unsigned int tramp_read[8]    __attribute__((aligned(16)));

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

static void lg_text(const char *k, const char *v, int maxlen)
{
	char buf[96];
	int i;
	lg(k, k_len(k));
	for (i = 0; i < maxlen - 1 && v[i]; i++) {
		char c = v[i];
		buf[i] = (c >= 32 && c < 127) ? c : '.';
	}
	buf[i] = 0;
	lg_s(buf);
}

/* ---------- string patch (v7) ---------- */

#define CPK_SIZE_JP   0x0EE454B0u
#define CPK_SIZE_TOL  0x02000000u

static int size_is_cpk(long sz)
{
	unsigned long u = (unsigned long)sz;
	unsigned long d;
	if (u == 0x0F1FE6A0ul) return 0;
	d = u > CPK_SIZE_JP ? u - CPK_SIZE_JP : CPK_SIZE_JP - u;
	return d <= CPK_SIZE_TOL;
}

static int wants_redirect(const char *s)
{
	long sz;
	if (k_contains(s, "P2PT_ALL")) return 1;
	if (k_contains(s, "sce_lbn")) {
		sz = parse_size_field(s);
		if (sz > 0 && size_is_cpk(sz)) return 1;
	}
	return 0;
}

static void do_patch(char *dst, int orig_len)
{
	int i;
	for (i = 0; i < orig_len; i++) dst[i] = 0;
	for (i = 0; CN_CPK[i] && i < orig_len; i++) dst[i] = CN_CPK[i];
	patched_count++;
}

static int scan_range(unsigned int start, unsigned int end, int log_strings)
{
	char *p = (char *)start;
	char *limit = (char *)end;
	int seen = 0;

	while (p < limit) {
		if (p[0] == 'd' && p[1] == 'i' && p[2] == 's' && p[3] == 'c' &&
		    p[4] == '0' && p[5] == ':') {
			char *s = p;
			int n = 0;
			int redirect;
			if (p > (char *)start) {
				unsigned char prev = (unsigned char)p[-1];
				if (prev >= 32 && prev < 127) { p++; continue; }
			}
			while (s[n] && n < 120) n++;
			seen++;
			redirect = wants_redirect(s);
			if (log_strings && found_count < 12) {
				found_count++;
				lg_text("FOUND ", s, 72);
			}
			if (redirect) {
				lg_hex("PATCH @", (unsigned int)s);
				do_patch(s, n);
			}
			p = s + n + 1;
			continue;
		}
		p += 1;
	}
	return seen;
}

/* ---------- hooks ---------- */

static int hook_open(const char *file, int flags, SceMode mode)
{
	int fd;
	open_calls++;
	if (k_contains(file, "disc0:") || k_contains(file, "sce_lbn"))
		lg_text("OPEN ", file, 72);
	if (k_contains(file, "P2PT_ALL") || (k_contains(file, "sce_lbn") && size_is_cpk(parse_size_field(file)))) {
		fd = real_open(CN_CPK, flags, mode);
		if (fd >= 0) { redirected++; lg_text("REDIR ", file, 72); return fd; }
		lg_text("REDIR-FAIL ", file, 72);
	}
	return real_open(file, flags, mode);
}

static int hook_open_async(const char *file, int flags, SceMode mode)
{
	return real_open_async(file, flags, mode);
}

static int hook_ctrl_peek(SceCtrlData *pad, int count)
{
	ctrl_calls++;
	return real_ctrl_peek(pad, count);
}

static int hook_ctrl_read(SceCtrlData *pad, int count)
{
	ctrl_calls++;
	return real_ctrl_read(pad, count);
}

/* ---------- code patching ---------- */

static void emit_jump(unsigned int *p, unsigned int dest)
{
	p[0] = 0x3C190000u | ((dest >> 16) & 0xFFFFu);
	p[1] = 0x37390000u | (dest & 0xFFFFu);
	p[2] = 0x03200008u;
	p[3] = 0x00000000u;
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

/* ---------- ticker ---------- */

static int ticker(SceSize args, void *argp)
{
	int i;
	(void)args; (void)argp;
	for (i = 0; i < 12; i++) {
		sceKernelDelayThread(3 * 1000 * 1000);
		lg_hex("tick open=", (unsigned int)open_calls);
		lg_hex("  ctrl=", (unsigned int)ctrl_calls);
		lg_hex("  redir=", (unsigned int)redirected);
	}
	return 0;
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	unsigned int a;
	SceUID thid;

	(void)args; (void)argp;

	log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_TRUNC, 0777);
	if (log_fd < 0)
		log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	lg_s("=== P2CN patch v8 probe boot ===");

	real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	real_open_async = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpenAsync);
	real_ctrl_peek = (ctrl_t)sctrlHENFindFunction("sceController_Service", "sceCtrl_driver", NID_sceCtrlPeek);
	real_ctrl_read = (ctrl_t)sctrlHENFindFunction("sceController_Service", "sceCtrl_driver", NID_sceCtrlRead);

	lg_hex("open=", (unsigned int)real_open);
	lg_hex("peek=", (unsigned int)real_ctrl_peek);
	lg_hex("read=", (unsigned int)real_ctrl_read);

	if (real_ctrl_peek) { install_inline((unsigned int)real_ctrl_peek, (void *)hook_ctrl_peek, tramp_peek); lg_s("hooked peek"); }
	if (real_ctrl_read) { install_inline((unsigned int)real_ctrl_read, (void *)hook_ctrl_read, tramp_read); lg_s("hooked read"); }
	if (real_open) { install_inline((unsigned int)real_open, (void *)hook_open, tramp_open); lg_s("hooked open"); }
	if (real_open_async) { install_inline((unsigned int)real_open_async, (void *)hook_open_async, tramp_open_a); lg_s("hooked open_async"); }

	scan_range(SCAN_START, SCAN_END, 1);
	lg_hex("string patches=", (unsigned int)patched_count);

	thid = sceKernelCreateThread("p2cn_tick", ticker, 0x20, 0x2000, 0, 0);
	if (thid >= 0) sceKernelStartThread(thid, 0, 0);

	a = 0; (void)a;
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_hex("STOP open=", (unsigned int)open_calls);
	lg_hex("STOP ctrl=", (unsigned int)ctrl_calls);
	lg_hex("STOP redir=", (unsigned int)redirected);
	sceIoClose(log_fd);
	return 0;
}
