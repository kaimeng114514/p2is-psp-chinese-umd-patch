/*
 * P2CN Patch v64 - patch the syscall table entry by the syscall number taken
 * from pspsys's own sceIoOpen stub (PRO's IsoFS replaces the table entry with
 * its own wrapper, so matching the original IoFileMgrForKernel address is not
 * enough). The replaced entry is kept and called for non-matching paths.
 */
#include <pspkernel.h>
#include <pspiofilemgr.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 65);
PSP_MAIN_THREAD_ATTR(0);

#define LOGFILE   "ms0:/P2CN/p2cn.log"
#define CN_CPK    "ms0:/P2CN/P2PT_ALL.cpk"
#define STUB_OFF  0x391CD4u
#define ENTRY_OFF 0x108u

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
extern void *sctrlHENFindFunction(char *mod, char *lib, unsigned int nid);

static STMOD_HANDLER prev_handler;
static int (*table_entry)(const char *path, int flags, int mode);
static int hooked;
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
static int k_streq(const char *a, const char *b)
{
	int i = 0;
	if (!a || !b) return 0;
	while (a[i] && b[i]) { if (a[i] != b[i]) return 0; i++; }
	return a[i] == 0 && b[i] == 0;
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
	if (!table_entry) return -1;
	return table_entry(path, flags, mode);
}

static unsigned int *get_systable(void)
{
	unsigned int t = 0;
	__asm__ volatile(".set push\n.word 0x40426000\nsw $2, %0\n.set pop" : "=m"(t) :: "$2");
	if (t < 0x88000000u || t >= 0x88400000u) return 0;
	return (unsigned int *)t;
}

static int patch_by_stub(SceModule2 *mod)
{
	unsigned int base, stub, w;
	unsigned int *st;
	int code;
	if (!mod) return 0;
	base = mod->text_addr;
	if (!base && mod->entry_addr) base = mod->entry_addr - ENTRY_OFF;
	lg_hex("h_text=", mod->text_addr);
	lg_hex("h_entry=", mod->entry_addr);
	lg_hex("h_seg0=", mod->segmentaddr[0]);
	if (!base) { lg_s("no base"); return 0; }
	stub = base + STUB_OFF;
	w = ((volatile unsigned int *)stub)[1];
	lg_hex("h_stub=", stub);
	lg_hex("h_sysw=", w);
	if ((w & 0x3Fu) != 0x0Cu) { lg_s("stub mismatch"); return 0; }
	code = (int)((w >> 6) & 0xFFFFFu);
	lg_hex("h_code=", (unsigned int)code);
	st = get_systable();
	if (!st) { lg_s("no systbl"); return 0; }
	st += 4;
	if (code <= 0 || code >= 0x2200) { lg_s("code range"); return 0; }
	{
		unsigned int old = st[code];
		lg_hex("h_old=", old);
		if (!((old >= 0x08000000u && old < 0x0A000000u) || (old >= 0x88000000u && old < 0x8A000000u))) {
			lg_s("old implausible");
			return 0;
		}
		table_entry = (int (*)(const char *, int, int))old;
		st[code] = (unsigned int)hook_sceIoOpen;
		lg_hex("h_new=", st[code]);
	}
	hooked = 1;
	return 1;
}

static int on_module_start(SceModule2 *mod)
{
	if (mod && k_streq(mod->modname, "pspsys") && !hooked) patch_by_stub(mod);
	return prev_handler ? prev_handler(mod) : 0;
}

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_s("=== P2CN patch v65 (stub-number hook) ===");
	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_s("handler set");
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
