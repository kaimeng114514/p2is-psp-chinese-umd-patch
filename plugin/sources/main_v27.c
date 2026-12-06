/*
 * P2CN Patch v27 - ARK-4 version using sctrlHookImportByNID.
 *
 * Why this should finally work:
 *   - PRO-B10's sctrlHENPatchSyscall had no effect and user-mode opens never
 *     reached our inline hook.
 *   - ARK-4 offers sctrlHookImportByNID(), which rewrites a specific import stub
 *     of a specific module.  If the stub is a user stub and our function is in
 *     kernel space, ARK converts the hook into a syscall automatically
 *     (sceKernelQuerySystemCall + "jr ra; syscall N").
 *   - Therefore our hook runs as a syscall handler in a *normal* thread
 *     context, NOT inside a driver callback, so reading the memory stick from
 *     it is legal (unlike v19-v26).
 *
 * The hook function must be exported (see exports_v27.exp) or
 * sceKernelQuerySystemCall will refuse to assign a syscall number.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 27);
PSP_MAIN_THREAD_ATTR(0);

/* from ARK-4 common/include/module2.h */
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

typedef int (*STMOD_HANDLER)(SceModule2 *);

extern STMOD_HANDLER sctrlHENSetStartModuleHandler(STMOD_HANDLER new_handler);
extern int sctrlHookImportByNID(SceModule2 *pMod, char *library, unsigned int nid, void *func);
extern unsigned int sctrlHENFindFunction(char *szMod, char *szLib, unsigned int nid);

#define NID_sceIoOpen  0x109F50BC
#define LOGFILE        "ms0:/P2CN/p2cn.log"
#define CN_CPK         "ms0:/P2CN/P2PT_ALL.cpk"

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);

static STMOD_HANDLER prev_handler;
static io_open_t real_open;
static int hooked_modules, hook_calls, redirects;
static int log_budget = 4000;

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

/* ---------- logging (normal context only) ---------- */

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
	char b[96];
	int i, n = 0;
	while (k && k[n]) n++;
	raw_write(k, n);
	for (i = 0; i < maxlen - 1 && v[i]; i++) { char c = v[i]; b[i] = (c >= 32 && c < 127) ? c : '.'; }
	b[i] = 0;
	lg_s(b);
}

/* ---------- the hook (exported so it can get a syscall number) ---------- */

int hook_open(const char *file, int flags, SceMode mode)
{
	hook_calls++;
	if (!real_open) {
		real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
		if (!real_open) return -1;
	}
	if (hook_calls <= 20) lg_text("OPEN ", file, 72);
	if (k_contains(file, "P2PT_ALL")) {
		int fd = real_open(CN_CPK, flags, mode);
		if (fd >= 0) { redirects++; lg_s("REDIR -> ms0 CPK"); return fd; }
		lg_s("REDIR failed");
	}
	return real_open(file, flags, mode);
}

/* ---------- module start handler ---------- */

static int on_module_start(SceModule2 *mod)
{
	if (mod && mod->modname[0] && hooked_modules < 8) {
		char *name = mod->modname;
		/* try both the user and kernel library names */
		if (sctrlHookImportByNID(mod, "IoFileMgrForUser", NID_sceIoOpen, (void *)hook_open) >= 0) {
			hooked_modules++;
			lg_text("HOOKED ", name, 40);
		}
	}
	return prev_handler ? prev_handler(mod) : 0;
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;

	lg_s("=== P2CN patch v27 (ARK-4 import hook) ===");

	real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	lg_hex("real_open=", (unsigned int)real_open);

	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_hex("prev_handler=", (unsigned int)prev_handler);
	lg_s("start-module handler registered");

	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_hex("STOP hooked_modules=", (unsigned int)hooked_modules);
	lg_hex("STOP hook_calls=", (unsigned int)hook_calls);
	lg_hex("STOP redirects=", (unsigned int)redirects);
	return 0;
}
