/*
 * P2CN Patch v28 - import-stub syscall hook on stock PRO-B10 (no ARK needed).
 *
 * ARK-4's sctrlHookImportByNID works by rewriting the importing module's stub
 * for a NID into "jr $ra; syscall N", where N is a syscall number obtained from
 * sceKernelQuerySystemCall(hook).  That converts a kernel function into a
 * user-callable syscall.
 *
 * PRO-B10 exports the same primitives:
 *   sctrlHENSetStartModuleHandler   (0x1C90BECB, confirmed used by pspstates)
 *   sctrlKernelQuerySystemCall      (0x56CEAF00)
 * so we can do it ourselves:
 *   1. on every module start, walk that module's stub tables
 *   2. find library "IoFileMgrForUser", NID sceIoOpen (0x109F50BC)
 *   3. ask the CFW for a syscall number for our exported hook_open
 *   4. rewrite the 8-byte stub to "jr $ra; syscall N"
 *
 * Our hook then runs as a syscall handler in the game's own thread context -
 * a completely normal context, where opening a file on ms0 is legal.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 28);
PSP_MAIN_THREAD_ATTR(0);

/* M33 / PRO layout of the module control block */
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
typedef int (*query_syscall_t)(void *func);

extern STMOD_HANDLER sctrlHENSetStartModuleHandler(STMOD_HANDLER new_handler);
extern unsigned int sctrlHENFindFunction(char *szMod, char *szLib, unsigned int nid);
extern int sceKernelQuerySystemCall(void *function);
extern int sceKernelGetModuleIdList(SceUID *readbuf, int readbufsize, int *idcount);

#define NID_sceIoOpen  0x109F50BC
#define NID_sceIoOpenA 0x89AA9906
#define NID_QuerySC    0x56CEAF00
#define LOGFILE        "ms0:/P2CN/p2cn.log"
#define CN_CPK         "ms0:/P2CN/P2PT_ALL.cpk"

static STMOD_HANDLER prev_handler;
static io_open_t real_open;

static int hooked_modules, hook_calls, redirects, patched_stubs;
static int log_budget = 20000;
static int logged_modules;

/* ---------- helpers ---------- */

static char lowc(char c) { return (c >= 'A' && c <= 'Z') ? (char)(c - 'A' + 'a') : c; }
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
static int k_len(const char *s) { int n = 0; while (s && s[n]) n++; return n; }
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
	int n = k_len(s);
	raw_write(s, n);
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

/* ---------- the hook (exported, gets a syscall number) ---------- */

int hook_open(const char *file, int flags, SceMode mode)
{
	hook_calls++;
	if (!real_open) {
		real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
		if (!real_open) return -1;
	}
	if (hook_calls <= 12) lg_text("OPEN ", file, 72);
	if (file && k_contains(file, "P2PT_ALL")) {
		int fd = real_open(CN_CPK, flags, mode);
		if (fd >= 0) { redirects++; lg_s("REDIR -> ms0 CPK"); return fd; }
		lg_s("REDIR failed");
	}
	return real_open(file, flags, mode);
}

/* ---------- import stub patching ---------- */

static void patch_stub(unsigned int stub, int syscall_nr)
{
	unsigned int *p = (unsigned int *)stub;
	p[0] = 0x03E00008u;                    /* jr   $ra        */
	p[1] = 0x0000000Cu | (syscall_nr << 6); /* syscall N       */
	patched_stubs++;
}

static int hook_module(SceModule2 *mod)
{
	unsigned char *base;
	unsigned int off = 0;

	if (!mod) return 0;

	hooked_modules++;
	if (!mod->stub_top || !mod->stub_size) return 0;
	base = (unsigned char *)mod->stub_top;

	while (off + sizeof(SceLibStubTable) <= mod->stub_size) {
		SceLibStubTable *imp = (SceLibStubTable *)(base + off);
		if (!imp->len) break;
		if (imp->libname && k_streq(imp->libname, "IoFileMgrForUser") && imp->nidtable) {
			int i;
			for (i = 0; i < imp->stubcount; i++) {
				if (imp->nidtable[i] == NID_sceIoOpen || imp->nidtable[i] == NID_sceIoOpenA) {
					unsigned int stub = (unsigned int)imp->stubtable + 8u * (unsigned int)i;
					int nr = sceKernelQuerySystemCall((void *)hook_open);
					if (nr >= 0) {
						lg_text("PATCH ", mod->modname, 32);
						lg_hex("  stub=", stub);
						lg_hex("  syscall=", (unsigned int)nr);
						lg_hex("  orig0=", ((volatile unsigned int *)stub)[0]);
						lg_hex("  orig1=", ((volatile unsigned int *)stub)[1]);
						patch_stub(stub, nr);
						lg_hex("  new0=", ((volatile unsigned int *)stub)[0]);
						lg_hex("  new1=", ((volatile unsigned int *)stub)[1]);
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
	if (patched_stubs == 0 && mod) hook_module(mod);
	return prev_handler ? prev_handler(mod) : 0;
}


static int is_system_module(const char *name)
{
	static const char *prefixes[] = { "sce", "SystemControl", "InfinityControl",
		"P2CNPatch", "stargate", "opnssmp", "pspsys", "sceKernelLibrary", 0 };
	int i, j;
	if (!name) return 1;
	for (i = 0; prefixes[i]; i++) {
		const char *p = prefixes[i];
		for (j = 0; p[j] && name[j] == p[j]; j++) ;
		if (!p[j]) return 1;
	}
	return 0;
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;

	lg_s("=== P2CN patch v34 ===");

	real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	lg_hex("real_open=", (unsigned int)real_open);

	lg_hex("query_syscall=", (unsigned int)sceKernelQuerySystemCall);

	/* wait for the game module to be loaded, patching every module we see */
	{
		SceUID ids[128];
		int round;
		for (round = 0; round < 400; round++) {
			int count = 0, i, game_seen = 0;
			if (sceKernelGetModuleIdList(ids, (int)sizeof(ids), &count) >= 0) {
				for (i = 0; i < count && i < 128; i++) {
					SceModule2 *m = (SceModule2 *)sceKernelFindModuleByUID(ids[i]);
					if (!m) continue;
					hook_module(m);
					if (!is_system_module(m->modname)) {
						game_seen = 1;
						lg_text("GAME ", m->modname, 40);
					}
				}
			}
			if (game_seen) break;
			sceKernelDelayThread(10000);
		}
		lg_hex("rounds=", (unsigned int)round);
	}

	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_hex("prev_handler=", (unsigned int)prev_handler);

	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_s("handler registered");
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_hex("STOP modules=", (unsigned int)hooked_modules);
	lg_hex("STOP stubs=", (unsigned int)patched_stubs);
	lg_hex("STOP calls=", (unsigned int)hook_calls);
	lg_hex("STOP redirects=", (unsigned int)redirects);
	return 0;
}
