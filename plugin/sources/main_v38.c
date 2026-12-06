/*
 * P2CN Patch v38 - ARK-4, patch the syscall table instead of import stubs.
 *
 * On ARK, sctrlHookImportByNID returned 0x8002013A for every module, which
 * means sceKernelQuerySystemCall(our_function) failed: our exported plugin
 * function is not registered as a syscall.
 *
 * sctrlHENPatchSyscall() avoids that entirely: the entry for sceIoOpen already
 * exists in the syscall table, so we just repoint it at our hook.  Our hook
 * then runs as a syscall handler in normal thread context.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 38);
PSP_MAIN_THREAD_ATTR(0);

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);
typedef int (*io_read_t)(SceUID fd, void *data, int size);

extern unsigned int sctrlHENFindFunction(char *szMod, char *szLib, unsigned int nid);
extern void sctrlHENPatchSyscall(void *addr, void *newaddr);
extern int sceKernelQuerySystemCall(void *function);

#define NID_sceIoOpen   0x109F50BC
#define NID_sceIoRead   0x6A638D83

#define LOGFILE         "ms0:/P2CN/p2cn.log"
#define CN_CPK          "ms0:/P2CN/P2PT_ALL.cpk"
#define CN_CPK_SIZE     0x0F1E0BB0u
#define UMD_CPK_SIZE    0x0EE454B0u

static io_open_t real_open;
static io_read_t real_read;
static int cnfd = -1;
static int cpk_fd = -1;
static int hook_calls, read_calls, redirects;
static int log_budget = 12000;

static char lowc(char c) { return (c >= 'A' && c <= 'Z') ? (char)(c - 'A' + 'a') : c; }
static int k_len(const char *s) { int n = 0; while (s && s[n]) n++; return n; }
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

static void raw_write(const char *s, int len)
{
	int fd;
	if (len <= 0 || log_budget <= 0) return;
	if (len > log_budget) len = log_budget;
	log_budget -= len;
	fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	if (fd >= 0) { sceIoWrite(fd, s, len); sceIoClose(fd); }
}
static void lg_s(const char *s) { raw_write(s, k_len(s)); raw_write("\r\n", 2); }
static void lg_hex(const char *k, unsigned int v)
{
	static const char d[] = "0123456789ABCDEF";
	char b[16];
	int i;
	raw_write(k, k_len(k));
	for (i = 0; i < 8; i++) b[i] = d[(v >> ((7 - i) * 4)) & 0xF];
	b[8] = 0;
	lg_s(b);
}
static void lg_text(const char *k, const char *v, int maxlen)
{
	char b[96];
	int i;
	raw_write(k, k_len(k));
	for (i = 0; i < maxlen - 1 && v && v[i]; i++) { char c = v[i]; b[i] = (c >= 32 && c < 127) ? c : '.'; }
	b[i] = 0;
	lg_s(b);
}

/* ---------- hooks ---------- */

int hook_open(const char *file, int flags, SceMode mode)
{
	hook_calls++;
	if (!real_open) return -1;
	if (hook_calls <= 20) lg_text("OPEN ", file, 72);
	if (file && k_contains(file, "P2PT_ALL")) {
		int fd = real_open(CN_CPK, flags, mode);
		if (fd >= 0) { redirects++; lg_s("REDIR -> ms0 CPK"); return fd; }
		lg_s("REDIR failed");
	}
	return real_open(file, flags, mode);
}

int hook_read(SceUID fd, void *data, int size)
{
	read_calls++;
	if (!real_read) return -1;

	if (cpk_fd < 0 && fd >= 0 && cnfd >= 0) {
		SceOff cur = sceIoLseek(fd, 0, PSP_SEEK_CUR);
		int end = (int)sceIoLseek(fd, 0, PSP_SEEK_END);
		sceIoLseek(fd, cur, PSP_SEEK_SET);
		if ((unsigned int)end == UMD_CPK_SIZE) {
			cpk_fd = fd;
			lg_s("CPK FD FOUND");
			lg_hex("  fd=", (unsigned int)fd);
		}
	}

	if (fd >= 0 && fd == cpk_fd && cnfd >= 0) {
		int pos = (int)sceIoLseek(fd, 0, PSP_SEEK_CUR);
		if (pos >= 0 && (unsigned int)pos < CN_CPK_SIZE) {
			int want = size, n;
			if ((unsigned int)pos + (unsigned int)want > CN_CPK_SIZE)
				want = (int)(CN_CPK_SIZE - (unsigned int)pos);
			sceIoLseek(cnfd, (SceOff)pos, PSP_SEEK_SET);
			n = sceIoRead(cnfd, data, want);
			if (n > 0) {
				sceIoLseek(fd, (SceOff)(pos + n), PSP_SEEK_SET);
				redirects++;
				if (redirects == 1) lg_hex("first REDIR len=", (unsigned int)n);
				return n;
			}
		}
		return real_read(fd, data, size);
	}
	return real_read(fd, data, size);
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;

	lg_s("=== P2CN patch v38 (ARK syscall table) ===");

	cnfd = sceIoOpen(CN_CPK, PSP_O_RDONLY, 0777);
	lg_hex("cnfd=", (unsigned int)cnfd);

	real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	real_read = (io_read_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoRead);
	lg_hex("real_open=", (unsigned int)real_open);
	lg_hex("real_read=", (unsigned int)real_read);
	lg_hex("qsc(real_open)=", (unsigned int)sceKernelQuerySystemCall((void *)real_open));
	lg_hex("qsc(hook_open)=", (unsigned int)sceKernelQuerySystemCall((void *)hook_open));

	if (real_open) {
		sctrlHENPatchSyscall((void *)real_open, (void *)hook_open);
		lg_s("patched open");
	}
	if (real_read) {
		sctrlHENPatchSyscall((void *)real_read, (void *)hook_read);
		lg_s("patched read");
	}

	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_s("ready");
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_hex("STOP opens=", (unsigned int)hook_calls);
	lg_hex("STOP reads=", (unsigned int)read_calls);
	lg_hex("STOP redirects=", (unsigned int)redirects);
	lg_hex("STOP cpk_fd=", (unsigned int)cpk_fd);
	return 0;
}
