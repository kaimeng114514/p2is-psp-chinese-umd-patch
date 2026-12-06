/*
 * P2CN Patch v37 - ARK-4, with diagnostics.
 *
 * v27 loaded fine on ARK (prev_handler changed) but produced no HOOKED line,
 * so the start-module handler either never fired for the game module or
 * sctrlHookImportByNID failed.  v37 logs both, and also sweeps the modules
 * that are already loaded when the plugin starts.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 37);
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

typedef int (*STMOD_HANDLER)(SceModule2 *);
typedef int (*io_open_t)(const char *file, int flags, SceMode mode);

extern STMOD_HANDLER sctrlHENSetStartModuleHandler(STMOD_HANDLER new_handler);
extern int sctrlHookImportByNID(SceModule2 *pMod, char *library, unsigned int nid, void *func);
extern unsigned int sctrlHENFindFunction(char *szMod, char *szLib, unsigned int nid);
extern int sceKernelGetModuleIdList(SceUID *readbuf, int readbufsize, int *idcount);

#define NID_sceIoOpen  0x109F50BC
#define LOGFILE        "ms0:/P2CN/p2cn.log"
#define CN_CPK         "ms0:/P2CN/P2PT_ALL.cpk"

static STMOD_HANDLER prev_handler;
static io_open_t real_open;
static int hooked_modules, hook_calls, redirects, seen_modules;
static int log_budget = 12000;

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

/* ---------- hook ---------- */

int hook_open(const char *file, int flags, SceMode mode)
{
	hook_calls++;
	if (!real_open) {
		real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
		if (!real_open) return -1;
	}
	if (hook_calls <= 20) lg_text("OPEN ", file, 72);
	if (file && k_contains(file, "P2PT_ALL")) {
		int fd = real_open(CN_CPK, flags, mode);
		if (fd >= 0) { redirects++; lg_s("REDIR -> ms0 CPK"); return fd; }
		lg_s("REDIR failed");
	}
	return real_open(file, flags, mode);
}

/* ---------- module hooking ---------- */

static void try_hook(SceModule2 *mod, const char *why)
{
	int r;

	if (!mod || !mod->modname[0]) return;

	seen_modules++;
	if (seen_modules <= 40) {
		lg_text(why, " ", 4);
		lg_text("  ", mod->modname, 32);
	}

	r = sctrlHookImportByNID(mod, "IoFileMgrForUser", NID_sceIoOpen, (void *)hook_open);
	if (seen_modules <= 40) lg_hex("    ret=", (unsigned int)r);
	if (r >= 0) {
		hooked_modules++;
		lg_text("HOOKED ", mod->modname, 32);
	}
}

static int on_module_start(SceModule2 *mod)
{
	try_hook(mod, "ST");
	return prev_handler ? prev_handler(mod) : 0;
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;

	lg_s("=== P2CN patch v37 (ARK diagnostics) ===");

	real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	lg_hex("real_open=", (unsigned int)real_open);

	/* sweep modules that are already loaded */
	{
		SceUID ids[128];
		int count = 0, i;
		int r = sceKernelGetModuleIdList(ids, (int)sizeof(ids), &count);
		lg_hex("idlist ret=", (unsigned int)r);
		lg_hex("idlist count=", (unsigned int)count);
		for (i = 0; i < count && i < 128; i++) {
			SceModule2 *m = (SceModule2 *)sceKernelFindModuleByUID(ids[i]);
			if (m) try_hook(m, "SW");
		}
	}

	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_hex("prev_handler=", (unsigned int)prev_handler);
	lg_hex("hooked=", (unsigned int)hooked_modules);
	lg_s("ready");
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_hex("STOP hooked=", (unsigned int)hooked_modules);
	lg_hex("STOP calls=", (unsigned int)hook_calls);
	lg_hex("STOP redirects=", (unsigned int)redirects);
	return 0;
}
