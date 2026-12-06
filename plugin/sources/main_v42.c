/*
 * P2CN Patch v41 - find the real syscall table and patch it by index.
 *
 * v40 showed sctrlHENPatchSyscall() silently does nothing on 6.60 ARK (hooks
 * never ran).  But sceKernelQuerySystemCall() works and tells us the *index*
 * of a function in the table:
 *     qsc(sceIoOpen) = 0x21A0, qsc(sceIoRead) = 0x2244 (example)
 *
 * So we scan kernel RAM for the address of sceIoOpen, derive the table base
 * from the index, and verify the base using sceIoRead's index before patching
 * anything.  Only if both entries match do we write our hooks.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 42);
PSP_MAIN_THREAD_ATTR(0);

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);
typedef int (*io_read_t)(SceUID fd, void *data, int size);
typedef int (*io_write_t)(SceUID fd, const void *data, int size);
typedef int (*io_close_t)(SceUID fd);
typedef SceOff (*io_lseek_t)(SceUID fd, SceOff ofs, int whence);

extern unsigned int sctrlHENFindFunction(char *szMod, char *szLib, unsigned int nid);
extern int sceKernelQuerySystemCall(void *function);

#define NID_sceIoOpen   0x109F50BC
#define NID_sceIoRead   0x6A638D83
#define NID_sceIoWrite  0x42EC03AC
#define NID_sceIoClose  0x810C4BC3
#define NID_sceIoLseek  0x27EB27B8

#define LOGFILE         "ms0:/P2CN/p2cn.log"
#define CN_CPK          "ms0:/P2CN/P2PT_ALL.cpk"
#define CN_CPK_SIZE     0x0F1E0BB0u
#define UMD_CPK_SIZE    0x0EE454B0u

#define KSEG_START      0x88000000u
#define KSEG_SIZE       0x00400000u

static io_open_t  real_open;
static io_read_t  real_read;
static io_write_t real_write;
static io_close_t real_close;
static io_lseek_t real_lseek;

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
	if (!real_open || !real_write || !real_close) return;
	if (len > log_budget) len = log_budget;
	log_budget -= len;
	fd = real_open(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	if (fd >= 0) { real_write(fd, s, len); real_close(fd); }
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

/* ---------- hooks ---------- */

int hook_open(const char *file, int flags, SceMode mode)
{
	hook_calls++;
	if (!real_open) return -1;
	if (file && k_contains(file, "P2PT_ALL")) {
		int fd = real_open(CN_CPK, flags, mode);
		if (fd >= 0) { redirects++; lg_s("REDIR -> ms0 CPK"); return fd; }
		lg_s("REDIR failed");
		return real_open(file, flags, mode);
	}
	return real_open(file, flags, mode);
}

int hook_read(SceUID fd, void *data, int size)
{
	read_calls++;
	if (!real_read || !real_lseek) return -1;

	if (cpk_fd < 0 && cnfd >= 0) {
		SceOff cur = real_lseek(fd, 0, PSP_SEEK_CUR);
		SceOff end = real_lseek(fd, 0, PSP_SEEK_END);
		real_lseek(fd, cur, PSP_SEEK_SET);
		if ((unsigned int)end == UMD_CPK_SIZE) {
			cpk_fd = fd;
			lg_s("CPK FD FOUND");
			lg_hex("  fd=", (unsigned int)fd);
		}
	}

	if (fd >= 0 && fd == cpk_fd && cnfd >= 0) {
		SceOff pos = real_lseek(fd, 0, PSP_SEEK_CUR);
		if (pos >= 0 && (unsigned int)pos < CN_CPK_SIZE) {
			int want = size, n;
			if ((unsigned int)pos + (unsigned int)want > CN_CPK_SIZE)
				want = (int)(CN_CPK_SIZE - (unsigned int)pos);
			real_lseek(cnfd, pos, PSP_SEEK_SET);
			n = real_read(cnfd, data, want);
			if (n > 0) {
				real_lseek(fd, pos + n, PSP_SEEK_SET);
				redirects++;
				if (redirects == 1) lg_hex("first REDIR len=", (unsigned int)n);
				return n;
			}
		}
		return real_read(fd, data, size);
	}
	return real_read(fd, data, size);
}

/* ---------- syscall table discovery ---------- */

static const unsigned int *alias_candidates(unsigned int f, unsigned int *out)
{
	out[0] = f;
	out[1] = f & 0x7FFFFFFFu;
	out[2] = f - 0x80000000u;
	out[3] = (f & 0x7FFFFFFFu) + 1;
	out[4] = f + 1;
	out[5] = (f & 0x0FFFFFFFu);          /* masked form used by sctrlHENPatchSyscall */
	return out;
}

static unsigned int find_table(unsigned int n1, unsigned int n2)
{
	unsigned int addr;
	unsigned int ao[6], ar[6];
	int i, j;
	unsigned int found = 0;

	alias_candidates((unsigned int)real_open, ao);
	alias_candidates((unsigned int)real_read, ar);

	for (addr = KSEG_START; addr < KSEG_START + KSEG_SIZE; addr += 4) {
		unsigned int val = *(volatile unsigned int *)addr;
		for (i = 0; i < 6; i++) {
			if (val != ao[i]) continue;
			{
				unsigned int base = addr - n1 * 4u;
				unsigned int *p;
				if (base & 0xF) continue;
				if (base < KSEG_START || base >= KSEG_START + KSEG_SIZE) continue;
				p = (unsigned int *)base;
				for (j = 0; j < 6; j++) {
					if (p[n2] == ar[j]) {
						lg_hex("HIT alias i=", (unsigned int)i);
						lg_hex("  realias j=", (unsigned int)j);
						lg_hex("  addr=", addr);
						lg_hex("  base=", base);
						found = base;
						if (j == 0) return base;
					}
				}
			}
		}
	}
	return found;
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	unsigned int n1, n2, base;

	(void)args; (void)argp;

	real_open  = (io_open_t) sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	real_read  = (io_read_t) sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoRead);
	real_write = (io_write_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoWrite);
	real_close = (io_close_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoClose);
	real_lseek = (io_lseek_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoLseek);

	lg_s("=== P2CN patch v42 (alias search) ===");
	lg_hex("real_open=", (unsigned int)real_open);
	lg_hex("real_read=", (unsigned int)real_read);

	cnfd = real_open(CN_CPK, PSP_O_RDONLY, 0777);
	lg_hex("cnfd=", (unsigned int)cnfd);

	n1 = (unsigned int)sceKernelQuerySystemCall((void *)real_open);
	n2 = (unsigned int)sceKernelQuerySystemCall((void *)real_read);
	lg_hex("n1=", n1);
	lg_hex("n2=", n2);

	base = find_table(n1, n2);
	lg_hex("base=", base);
	if (base) {
		unsigned int *tab = (unsigned int *)base;
		tab[n1] = (unsigned int)hook_open;
		tab[n2] = (unsigned int)hook_read;
		sceKernelDcacheWritebackAll();
		sceKernelIcacheInvalidateAll();
		lg_s("table patched");
	}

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
