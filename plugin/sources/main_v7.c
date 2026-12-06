/*
 * P2CN Patch v7 - LayeredFS-style file redirection for Persona 2: Innocent Sin (PSP)
 *
 * v6 result: sceIoOpen's address is not present in any syscall-table-like
 * structure we can find, and user-mode opens never reach the inline hook.
 *
 * v7 abandons syscall hooking and edits the game's own in-memory path strings
 * instead: the EBOOT contains plain ASCII paths such as
 *   disc0:/PSP_GAME/USRDIR/pack/P2PT_ALL.cpk
 *   disc0:/sce_lbn0x00043dc0_size0x0ee454b0
 * We scan user RAM for every "disc0:" string, log them all (this finally tells
 * us the retail ULJM build's real LBA/size table), then rewrite the P2PT_ALL
 * entries to point at ms0:/P2CN/P2PT_ALL.cpk.
 * A retry thread keeps scanning for a few seconds in case the module is not
 * resident yet when this plugin starts.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 7);
PSP_MAIN_THREAD_ATTR(0);

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);

#define CN_CPK   "ms0:/P2CN/P2PT_ALL.cpk"
#define LOGFILE  "ms0:/P2CN/p2cn.log"

#define SCAN_START 0x08800000u
#define SCAN_END   0x09A00000u

static int log_fd = -1;
static int log_budget = 12000;
static int patched_count;
static int found_count;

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

/* ---------- detection ---------- */

#define CPK_SIZE_JP   0x0EE454B0u
#define CPK_SIZE_TOL  0x02000000u

static int size_is_cpk(long sz)
{
	unsigned long u = (unsigned long)sz;
	unsigned long d;
	if (u == 0x0F1FE6A0ul) return 0;   /* I020.DAT */
	d = u > CPK_SIZE_JP ? u - CPK_SIZE_JP : CPK_SIZE_JP - u;
	return d <= CPK_SIZE_TOL;
}

/* returns 1 if this string should be redirected to the CN cpk */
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

/* scan the given range; returns number of disc0 strings seen this round */
static int scan_range(unsigned int start, unsigned int end, int log_strings)
{
	char *p = (char *)start;
	char *limit = (char *)end;
	int seen = 0;

	while (p < limit) {
		/* look for "disc0:" */
		if (p[0] == 'd' && p[1] == 'i' && p[2] == 's' && p[3] == 'c' &&
		    p[4] == '0' && p[5] == ':') {
			char *s = p;
			int n = 0;
			int redirect;
			/* make sure it is the start of a string */
			if (p > (char *)start) {
				unsigned char prev = (unsigned char)p[-1];
				if (prev >= 32 && prev < 127) { p++; continue; }
			}
			while (s[n] && n < 120) n++;
			seen++;
			redirect = wants_redirect(s);
			if (log_strings && found_count < 40) {
				found_count++;
				lg_hex("FOUND @", (unsigned int)s);
				lg_text("  ", s, 80);
			}
			if (redirect) {
				lg_hex("PATCH @", (unsigned int)s);
				lg_text("  ", s, 80);
				do_patch(s, n);
			}
			p = s + n + 1;
			continue;
		}
		p += 1;
	}
	return seen;
}

/* ---------- retry thread ---------- */

static int scan_thread(SceSize args, void *argp)
{
	int i;
	(void)args; (void)argp;
	for (i = 0; i < 20; i++) {
		int n;
		sceKernelDelayThread(500 * 1000);
		n = scan_range(SCAN_START, SCAN_END, 1);
		if (n > 0 && patched_count > 0) break;
	}
	lg_hex("THREAD done patched=", (unsigned int)patched_count);
	return 0;
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	int seen;
	SceUID thid;

	(void)args; (void)argp;

	log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_TRUNC, 0777);
	if (log_fd < 0)
		log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	lg_s("=== P2CN patch v7 boot ===");

	seen = scan_range(SCAN_START, SCAN_END, 1);
	lg_hex("scan1 disc0 strings=", (unsigned int)seen);
	lg_hex("scan1 patched=", (unsigned int)patched_count);

	if (patched_count == 0) {
		thid = sceKernelCreateThread("p2cn_scan", scan_thread, 0x20, 0x2000, 0, 0);
		if (thid >= 0) sceKernelStartThread(thid, 0, 0);
		lg_hex("retry thread=", (unsigned int)thid);
	}

	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_hex("STOP patched=", (unsigned int)patched_count);
	sceIoClose(log_fd);
	return 0;
}

