/*
 * P2CN Patch v35 - redirect reads of the already-open CPK handle.
 *
 * v34 showed the game module (pspsys) is loaded and started BEFORE game.txt
 * plugins run, and it already holds an open handle on
 * /PSP_GAME/USRDIR/pack/P2PT_ALL.cpk.  Patching its sceIoOpen stub is
 * therefore useless: the game never opens the file again.
 *
 * v35 patches sceIoRead instead.  On the first read of each file descriptor we
 * check its size; the CPK's retail extent (249,856,176 bytes) identifies it.
 * From then on every read of that descriptor is served from
 * ms0:/P2CN/P2PT_ALL.cpk at the same offset.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 35);
PSP_MAIN_THREAD_ATTR(0);

typedef struct SceModule2_s {
	struct SceModule2_s *next;
	unsigned short attribute;
	unsigned char version[2];
	char modname[27];
	char terminal;
	char mod_state;
	char unk1;
	char unk2[2];
	unsigned int unk3;
	int modid;
	unsigned int unk4;
	int mem_id;
	unsigned int mpid_text;
	unsigned int mpid_data;
	void *ent_top;
	unsigned int ent_size;
	void *stub_top;
	unsigned int stub_size;
	unsigned int entry_addr_;
	unsigned int unk5[4];
	unsigned int entry_addr;
	unsigned int gp_value;
	unsigned int text_addr;
	unsigned int text_size;
	unsigned int data_size;
	unsigned int bss_size;
	unsigned int nsegment;
	unsigned int segmentaddr[4];
	unsigned int segmentsize[4];
} SceModule2;

typedef struct {
	const char *libname;
	unsigned char version[2];
	unsigned short attribute;
	unsigned char len;
	unsigned char vstubcount;
	unsigned short stubcount;
	unsigned int *nidtable;
	void *stubtable;
} SceLibStubTable;

typedef int (*STMOD_HANDLER)(SceModule2 *);
typedef int (*io_open_t)(const char *file, int flags, SceMode mode);
typedef int (*io_read_t)(SceUID fd, void *data, int size);

extern STMOD_HANDLER sctrlHENSetStartModuleHandler(STMOD_HANDLER new_handler);
extern unsigned int sctrlHENFindFunction(char *szMod, char *szLib, unsigned int nid);
extern int sceKernelQuerySystemCall(void *function);
extern int sceKernelGetModuleIdList(SceUID *readbuf, int readbufsize, int *idcount);

#define NID_sceIoOpen   0x109F50BC
#define NID_sceIoOpenA  0x89AA9906
#define NID_sceIoRead   0x6A638D83
#define NID_sceIoLseek  0x27EB27B8

#define LOGFILE         "ms0:/P2CN/p2cn.log"
#define CN_CPK          "ms0:/P2CN/P2PT_ALL.cpk"
#define CN_CPK_SIZE     0x0F1E0BB0u
#define UMD_CPK_SIZE    0x0EE454B0u   /* 249,856,176 */

static STMOD_HANDLER prev_handler;
static io_open_t real_open;
static io_read_t real_read;
static int cnfd = -1;
static int cpk_fd = -1;
static int patched_stubs, hook_calls, redirects, read_calls;
static int log_budget = 20000;

/* ---------- helpers ---------- */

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
static int k_streq(const char *a, const char *b)
{
	int i = 0;
	if (!a || !b) return 0;
	while (a[i] && b[i]) { if (a[i] != b[i]) return 0; i++; }
	return a[i] == 0 && b[i] == 0;
}

/* ---------- logging ---------- */

static void raw_write(const char *s, int len)
{
	int fd;
	if (len <= 0 || log_budget <= 0) return;
	if (len > log_budget) len = log_budget;
	log_budget -= len;
	fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	if (fd >= 0) { sceIoWrite(fd, s, len); sceIoClose(fd); }
}
static void lg_s(const char *s)
{
	raw_write(s, k_len(s));
	raw_write("\r\n", 2);
}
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

/* ---------- hooks (exported, get syscall numbers) ---------- */

int hook_open(const char *file, int flags, SceMode mode)
{
	hook_calls++;
	if (!real_open) {
		real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
		if (!real_open) return -1;
	}
	if (k_contains(file, "P2PT_ALL")) {
		int fd = real_open(CN_CPK, flags, mode);
		if (fd >= 0) { redirects++; lg_s("REDIR OPEN"); return fd; }
	}
	return real_open(file, flags, mode);
}

int hook_read(SceUID fd, void *data, int size)
{
	read_calls++;
	if (!real_read) {
		real_read = (io_read_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoRead);
		if (!real_read) return -1;
	}

	/* identify the CPK handle by its size the first time we see it */
	if (cpk_fd < 0 && fd >= 0 && cnfd >= 0) {
		SceOff cur = sceIoLseek(fd, 0, PSP_SEEK_CUR);
		int end = (int)sceIoLseek(fd, 0, PSP_SEEK_END);
		sceIoLseek(fd, cur, PSP_SEEK_SET);
		if ((unsigned int)end == UMD_CPK_SIZE) {
			cpk_fd = fd;
			lg_s("CPK FD FOUND");
			lg_hex("  fd=", (unsigned int)fd);
		} else if (read_calls < 4) {
			lg_hex("first read fd=", (unsigned int)fd);
			lg_hex("  size=", (unsigned int)end);
			lg_hex("  len=", (unsigned int)size);
		}
	}

	if (fd >= 0 && fd == cpk_fd && cnfd >= 0) {
		int pos = (int)sceIoLseek(fd, 0, PSP_SEEK_CUR);
		if (pos >= 0 && (unsigned int)pos < CN_CPK_SIZE) {
			int want = size;
			int n;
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

static void patch_stub(unsigned int stub, int syscall_nr)
{
	unsigned int *p = (unsigned int *)stub;
	p[0] = 0x03E00008u;
	p[1] = 0x0000000Cu | ((unsigned int)syscall_nr << 6);
	patched_stubs++;
}

static int hook_module(SceModule2 *mod)
{
	unsigned char *base;
	unsigned int off = 0;

	if (!mod || !mod->stub_top || !mod->stub_size) return 0;
	base = (unsigned char *)mod->stub_top;

	while (off + sizeof(SceLibStubTable) <= mod->stub_size) {
		SceLibStubTable *imp = (SceLibStubTable *)(base + off);
		if (!imp->len) break;
		if (imp->libname && k_streq(imp->libname, "IoFileMgrForUser") && imp->nidtable) {
			int i;
			for (i = 0; i < imp->stubcount; i++) {
				unsigned int nid = imp->nidtable[i];
				if (nid == NID_sceIoOpen || nid == NID_sceIoOpenA || nid == NID_sceIoRead) {
					unsigned int stub = (unsigned int)imp->stubtable + 8u * (unsigned int)i;
					int nr;
					/* do not patch the same stub twice */
					if (((volatile unsigned int *)stub)[0] == 0x03E00008u &&
					    (((volatile unsigned int *)stub)[1] >> 6) == 0x2132u) {
						continue;
					}
					nr = sceKernelQuerySystemCall((void *)((nid == NID_sceIoRead) ? hook_read : hook_open));
					if (nr >= 0) {
						lg_text("PATCH ", mod->modname, 32);
						lg_hex("  nid=", nid);
						lg_hex("  syscall=", (unsigned int)nr);
						patch_stub(stub, nr);
					}
				}
			}
		}
		off += (unsigned int)imp->len * 4u;
	}
	return 0;
}

static int on_module_start(SceModule2 *mod)
{
	hook_module(mod);
	return prev_handler ? prev_handler(mod) : 0;
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	int round;

	(void)args; (void)argp;

	lg_s("=== P2CN patch v35 (read redirection) ===");

	cnfd = sceIoOpen(CN_CPK, PSP_O_RDONLY, 0777);
	lg_hex("cnfd=", (unsigned int)cnfd);
	if (cnfd < 0) return 1;

	real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	real_read = (io_read_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoRead);
	lg_hex("real_open=", (unsigned int)real_open);
	lg_hex("real_read=", (unsigned int)real_read);

	for (round = 0; round < 100; round++) {
		SceUID ids[128];
		int count = 0, i;
		if (sceKernelGetModuleIdList(ids, (int)sizeof(ids), &count) >= 0) {
			for (i = 0; i < count && i < 128; i++) {
				SceModule2 *m = (SceModule2 *)sceKernelFindModuleByUID(ids[i]);
				if (m) hook_module(m);
			}
		}
		if (patched_stubs > 0) break;
		sceKernelDelayThread(10000);
	}
	lg_hex("patched_stubs=", (unsigned int)patched_stubs);

	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_s("ready");
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_hex("STOP stubs=", (unsigned int)patched_stubs);
	lg_hex("STOP reads=", (unsigned int)read_calls);
	lg_hex("STOP redirects=", (unsigned int)redirects);
	lg_hex("STOP cpk_fd=", (unsigned int)cpk_fd);
	return 0;
}
