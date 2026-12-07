/*
 * P2CN Patch v50 - instrumented user-mode trampoline installer.
 *
 * Block layout (allocated from the USER partition, 0x08800000 range):
 *   0x000  trampoline code (TRAMP_SIZE)
 *   0x100  "ms0:/P2CN/P2PT_ALL.cpk"
 *   0x180  saved original stub (jr ra; syscall N)
 *   0x190  calls counter   (u32)
 *   0x194  redirect counter(u32)
 *   0x1C0  last seen path  (64 bytes)
 *
 * module_stop dumps the counters and the last path, so we can tell whether the
 * stub is actually used and what strings arrive.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>
#include <psploadcore.h>

#include "trampoline.h"

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 60);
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

extern STMOD_HANDLER sctrlHENSetStartModuleHandler(STMOD_HANDLER new_handler);
extern unsigned int sctrlHENFindFunction(char *szMod, char *szLib, unsigned int nid);
extern int sceKernelGetModuleIdList(SceUID *readbuf, int readbufsize, int *idcount);
extern SceUID sceKernelAllocPartitionMemory(int partition, const char *name, int type, SceSize size, void *addr);
extern void *sceKernelGetBlockHeadAddr(SceUID uid);

#define NID_sceIoOpen  0x109F50BC
#define LOGFILE        "ms0:/P2CN/p2cn.log"
#define CN_CPK         "ms0:/P2CN/P2PT_ALL.cpk"

#define BLOCK_SIZE     0x400
#define OFF_PATH       0x200
#define OFF_STUB       0x280
#define OFF_CALLS      0x290
#define OFF_REDIR      0x294
#define OFF_LPATH      0x2C0

static STMOD_HANDLER prev_handler;
static unsigned char *block;
static int installed;
static int patched_modules;

/* ---------- logging ---------- */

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
	while (k && k[n]) n++;
	raw_write(k, n);
	for (i = 0; i < maxlen - 1 && v && v[i]; i++) { char c = v[i]; b[i] = (c >= 32 && c < 127) ? c : '.'; }
	b[i] = 0;
	lg_s(b);
}
static int k_streq(const char *a, const char *b)
{
	int i = 0;
	if (!a || !b) return 0;
	while (a[i] && b[i]) { if (a[i] != b[i]) return 0; i++; }
	return a[i] == 0 && b[i] == 0;
}
static void write_word(unsigned char *p, unsigned int v)
{
	p[0] = (unsigned char)(v & 0xFF);
	p[1] = (unsigned char)((v >> 8) & 0xFF);
	p[2] = (unsigned char)((v >> 16) & 0xFF);
	p[3] = (unsigned char)((v >> 24) & 0xFF);
}
static void patch_addr(unsigned char *p, int off_hi, int off_lo, unsigned int addr, unsigned int op_hi, unsigned int op_lo)
{
	write_word(p + off_hi, op_hi | (addr >> 16));
	write_word(p + off_lo, op_lo | (addr & 0xFFFF));
}

static int patch_module(SceModule2 *mod)
{
	unsigned char *base;
	unsigned int off = 0;

	if (!mod || !mod->stub_top || !mod->stub_size || !block) return 0;
	base = (unsigned char *)mod->stub_top;

	while (off + sizeof(SceLibStubTable) <= mod->stub_size) {
		SceLibStubTable *imp = (SceLibStubTable *)(base + off);
		if (!imp->len) break;
		if (imp->libname && k_streq(imp->libname, "IoFileMgrForUser") && imp->nidtable) {
			int i;
			for (i = 0; i < imp->stubcount; i++) {
				unsigned int *stub, *orig;
				unsigned int tramp;
				if (imp->nidtable[i] != NID_sceIoOpen) continue;

				stub = (unsigned int *)imp->stubtable + 2 * i;
				orig = (unsigned int *)(block + OFF_STUB);
				tramp = (unsigned int)block;
				if (stub[0] == (0x08000000u | ((tramp >> 2) & 0x03FFFFFFu)) && stub[1] == 0)
					continue;

				orig[0] = stub[0];
				orig[1] = stub[1];

				patch_addr(block, TRAMP_OFF_PATH_HI, TRAMP_OFF_PATH_LO, (unsigned int)(block + OFF_PATH), 0x3C080000u, 0x35080000u);
				patch_addr(block, TRAMP_OFF_STUB_HI, TRAMP_OFF_STUB_LO, (unsigned int)orig, 0x3C190000u, 0x37390000u);
				patch_addr(block, TRAMP_OFF_CALLS_HI, TRAMP_OFF_CALLS_LO, (unsigned int)(block + OFF_CALLS), 0x3C0C0000u, 0x358C0000u);
				patch_addr(block, TRAMP_OFF_LPATH_HI, TRAMP_OFF_LPATH_LO, (unsigned int)(block + OFF_LPATH), 0x3C0E0000u, 0x35CE0000u);
				patch_addr(block, TRAMP_OFF_REDIR_HI, TRAMP_OFF_REDIR_LO, (unsigned int)(block + OFF_REDIR), 0x3C180000u, 0x37180000u);

				stub[0] = 0x08000000u | ((tramp >> 2) & 0x03FFFFFFu);
				stub[1] = 0;

				sceKernelDcacheWritebackAll();
				sceKernelIcacheInvalidateAll();
				if (!installed) installed = 1;
				patched_modules++;
				lg_text("STUB PATCHED ", mod->modname, 32);
			}
		}
		off += (unsigned int)imp->len * 4u;
	}
	return patched_modules ? 1 : 0;
}

static int patch_by_offset(SceModule2 *mod);

static int on_module_start(SceModule2 *mod)
{
	if (mod && k_streq(mod->modname, "pspsys")) { patch_module(mod); patch_by_offset(mod); }
	return prev_handler ? prev_handler(mod) : 0;
}

static int patch_by_offset(SceModule2 *mod)
{
	unsigned int target;
	unsigned int *stub, *orig;
	unsigned int tramp;
	if (!mod || !mod->text_addr) return 0;
	target = mod->text_addr + 0x391CD4u;
	stub = (unsigned int *)target;
	orig = (unsigned int *)(block + OFF_STUB);
	tramp = (unsigned int)block;
	if (stub[0] != 0x03E00008u) return 0;
	if ((stub[1] & 0x3Fu) != 0x0Cu) return 0;
	orig[0] = stub[0];
	orig[1] = stub[1];
	patch_addr(block, TRAMP_OFF_PATH_HI, TRAMP_OFF_PATH_LO, (unsigned int)(block + OFF_PATH), 0x3C080000u, 0x35080000u);
	patch_addr(block, TRAMP_OFF_STUB_HI, TRAMP_OFF_STUB_LO, (unsigned int)orig, 0x3C190000u, 0x37390000u);
	patch_addr(block, TRAMP_OFF_CALLS_HI, TRAMP_OFF_CALLS_LO, (unsigned int)(block + OFF_CALLS), 0x3C0C0000u, 0x358C0000u);
	patch_addr(block, TRAMP_OFF_LPATH_HI, TRAMP_OFF_LPATH_LO, (unsigned int)(block + OFF_LPATH), 0x3C0E0000u, 0x35CE0000u);
	patch_addr(block, TRAMP_OFF_REDIR_HI, TRAMP_OFF_REDIR_LO, (unsigned int)(block + OFF_REDIR), 0x3C180000u, 0x37180000u);
	stub[0] = 0x08000000u | ((tramp >> 2) & 0x03FFFFFFu);
	stub[1] = 0;
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	patched_modules++;
	lg_hex("offset patch at ", target);
	return 1;
}

static int patch_thread(SceSize args, void *argp)
{
	int i;
	(void)args; (void)argp;
	for (i = 0; i < 2000; i++) {
		SceModule2 *m = (SceModule2 *)sceKernelFindModuleByName("pspsys");
		if (m && m->stub_top && m->stub_size && m->text_addr) {
			int before = patched_modules;
			patch_module(m);
			patch_by_offset(m);
			if (patched_modules != before) lg_hex("poll patch iter=", (unsigned int)i);
		}
		sceKernelDelayThread(5000);
	}
	lg_hex("poll done patched=", (unsigned int)patched_modules);
	return 0;
}

int module_start(SceSize args, void *argp)
{
	SceUID uid;
	int i;

	(void)args; (void)argp;

	lg_s("=== P2CN patch v60 (offset autopatch) ===");

	uid = sceKernelAllocPartitionMemory(2, "p2cn", 0, BLOCK_SIZE, 0);
	lg_hex("uid=", (unsigned int)uid);
	if (uid < 0) return 1;
	block = (unsigned char *)sceKernelGetBlockHeadAddr(uid);
	lg_hex("block=", (unsigned int)block);
	if (!block) return 1;
	if ((unsigned int)block < 0x08800000u || (unsigned int)block >= 0x0A000000u) {
		lg_s("block not in user space");
		return 1;
	}

	for (i = 0; i < BLOCK_SIZE; i++) block[i] = 0;
	for (i = 0; i < TRAMP_SIZE; i++) block[i] = tramp_blob[i];
	{
		const char *s = CN_CPK;
		char *p = (char *)(block + OFF_PATH);
		for (i = 0; s[i]; i++) p[i] = s[i];
		p[i] = 0;
	}

	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();

	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);

	{
		SceUID ids[128];
		int count = 0;
		if (sceKernelGetModuleIdList(ids, (int)sizeof(ids), &count) >= 0) {
			int k;
			for (k = 0; k < count && k < 128; k++) {
				SceModule2 *m = (SceModule2 *)sceKernelFindModuleByUID(ids[k]);
				if (m && k_streq(m->modname, "pspsys")) patch_module(m);
			}
		}
	}

	{
		SceUID thid = sceKernelCreateThread("p2cn_patch", patch_thread, 0x20, 0x1000, 0, 0);
		lg_hex("thread=", (unsigned int)thid);
		if (thid >= 0) sceKernelStartThread(thid, 0, 0);
	}
	lg_hex("installed=", (unsigned int)installed);
	lg_hex("patched_modules=", (unsigned int)patched_modules);
	lg_s("ready");
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	if (block) {
		lg_hex("STOP calls=", *(volatile unsigned int *)(block + OFF_CALLS));
		lg_hex("STOP redir=", *(volatile unsigned int *)(block + OFF_REDIR));
		lg_text("STOP last=", (const char *)(block + OFF_LPATH), 72);
	}
	lg_hex("STOP installed=", (unsigned int)installed);
	return 0;
}
