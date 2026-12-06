/*
 * P2CN Patch v48 - install the user-mode sceIoOpen trampoline.
 *
 * Unlike v27-v36 this does NOT ask the CFW for a syscall number (which is
 * impossible on 6.60).  Instead:
 *
 *   1. allocate a block of USER memory
 *   2. copy the trampoline blob there
 *   3. append the replacement path and a copy of the original import stub
 *   4. patch the blob's lui/ori immediates with those addresses
 *   5. rewrite the game module's sceIoOpen stub to "j trampoline"
 *
 * The game's calls then enter code running in USER mode, which may call
 * sceIoOpen normally - no syscall-table tricks, no driver callbacks.
 *
 * NOTE: written offline, not yet tested on hardware.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

#include "trampoline.h"

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 49);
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
extern int sceKernelDelayThread(unsigned int usec);

#define NID_sceIoOpen  0x109F50BC
#define LOGFILE        "ms0:/P2CN/p2cn.log"
#define CN_CPK         "ms0:/P2CN/P2PT_ALL.cpk"

#define BLOCK_SIZE     0x400
#define OFF_PATH       0x100
#define OFF_STUB       0x180

static STMOD_HANDLER prev_handler;
static unsigned char *block;
static int installed, redirected;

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
	char b[64];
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

/* ---------- trampoline installation ---------- */

static void write_word(unsigned char *p, unsigned int v)
{
	p[0] = (unsigned char)(v & 0xFF);
	p[1] = (unsigned char)((v >> 8) & 0xFF);
	p[2] = (unsigned char)((v >> 16) & 0xFF);
	p[3] = (unsigned char)((v >> 24) & 0xFF);
}

static int patch_module(SceModule2 *mod)
{
	unsigned char *base;
	unsigned int off = 0;

	if (!mod || !mod->stub_top || !mod->stub_size) return 0;
	if (!block) return 0;
	base = (unsigned char *)mod->stub_top;

	while (off + sizeof(SceLibStubTable) <= mod->stub_size) {
		SceLibStubTable *imp = (SceLibStubTable *)(base + off);
		if (!imp->len) break;
		if (imp->libname && k_streq(imp->libname, "IoFileMgrForUser") && imp->nidtable) {
			int i;
			for (i = 0; i < imp->stubcount; i++) {
				if (imp->nidtable[i] != NID_sceIoOpen) continue;
				{
					unsigned int *stub = (unsigned int *)imp->stubtable + 2 * i;
					unsigned int *orig = (unsigned int *)(block + OFF_STUB);
					unsigned int *path = (unsigned int *)(block + OFF_PATH);
					unsigned int tramp = (unsigned int)block;

					if (installed) return 0;

					/* save the original two instructions */
					orig[0] = stub[0];
					orig[1] = stub[1];

					/* patch our blob's absolutes */
					write_word(block + TRAMP_OFF_PATH_HI, 0x3C080000u | ((unsigned int)path >> 16));
					write_word(block + TRAMP_OFF_PATH_LO, 0x35080000u | ((unsigned int)path & 0xFFFF));
					write_word(block + TRAMP_OFF_STUB_HI, 0x3C190000u | ((unsigned int)orig >> 16));
					write_word(block + TRAMP_OFF_STUB_LO, 0x37390000u | ((unsigned int)orig & 0xFFFF));

					/* redirect the game stub: j trampoline */
					stub[0] = 0x08000000u | ((tramp >> 2) & 0x03FFFFFFu);
					stub[1] = 0;

					sceKernelDcacheWritebackAll();
					sceKernelIcacheInvalidateAll();
					installed = 1;
					lg_text("STUB PATCHED ", mod->modname, 32);
					return 1;
				}
			}
		}
		off += (unsigned int)imp->len * 4u;
	}
	return 0;
}

static int on_module_start(SceModule2 *mod)
{
	if (!installed) patch_module(mod);
	return prev_handler ? prev_handler(mod) : 0;
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	SceUID uid;
	char *p;
	int i;

	(void)args; (void)argp;

	lg_s("=== P2CN patch v49 (user trampoline) ===");

	uid = sceKernelAllocPartitionMemory(2 /* USER */, "p2cn", 0 /* PSP_SMEM_Low */, BLOCK_SIZE, 0);
	lg_hex("uid=", (unsigned int)uid);
	if (uid < 0) return 1;
	block = (unsigned char *)sceKernelGetBlockHeadAddr(uid);
	lg_hex("block=", (unsigned int)block);
	if (!block) return 1;
	if ((unsigned int)block < 0x08800000u || (unsigned int)block >= 0x0A000000u) {
		lg_s("block not in user space - aborting");
		return 1;
	}

	/* zero the block */
	for (i = 0; i < BLOCK_SIZE; i++) block[i] = 0;

	/* copy the trampoline */
	for (i = 0; i < TRAMP_SIZE; i++) block[i] = tramp_blob[i];

	/* path string */
	p = (char *)(block + OFF_PATH);
	{
		const char *s = CN_CPK;
		for (i = 0; s[i]; i++) p[i] = s[i];
		p[i] = 0;
	}

	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();

	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_hex("prev_handler=", (unsigned int)prev_handler);

	/* also try modules that are already loaded */
	{
		SceUID ids[128];
		int count = 0;
		if (sceKernelGetModuleIdList(ids, (int)sizeof(ids), &count) >= 0) {
			int k;
			lg_hex("modules=", (unsigned int)count);
			for (k = 0; k < count && k < 128 && !installed; k++)
				patch_module((SceModule2 *)sceKernelFindModuleByUID(ids[k]));
		}
	}

	lg_hex("installed=", (unsigned int)installed);
	lg_s("ready");
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_hex("STOP installed=", (unsigned int)installed);
	lg_hex("STOP redirected=", (unsigned int)redirected);
	return 0;
}
