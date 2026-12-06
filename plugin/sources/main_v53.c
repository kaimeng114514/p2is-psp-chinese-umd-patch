/*
 * P2CN Patch v53 - self-reporting trampoline.
 *
 * Same idea as v52, but the trampoline writes the first 5 incoming paths to
 * ms0:/P2CN/p2cn.log by itself (using the saved original sceIoOpen stub plus
 * synthesized sceIoWrite/sceIoClose stubs).  That finally tells us which path
 * strings the game's sceIoOpen stub actually receives.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

#include "trampoline.h"

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 53);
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
extern int sceKernelQuerySystemCall(void *function);

#define NID_sceIoOpen   0x109F50BC
#define NID_sceIoWrite  0x42EC03AC
#define NID_sceIoClose  0x810C4BC3
#define LOGFILE         "ms0:/P2CN/p2cn.log"
#define CN_CPK          "ms0:/P2CN/P2PT_ALL.cpk"

#define BLOCK_SIZE   0x400
#define OFF_CNPATH   0x100
#define OFF_LOGPATH  0x120
#define OFF_ORIGSTUB 0x180
#define OFF_WSTUB    0x188
#define OFF_CSTUB    0x190
#define OFF_FDSLOT   0x1A0
#define OFF_CNTSLOT  0x1A4

static STMOD_HANDLER prev_handler;
static unsigned char *block;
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
static void patch_pair(unsigned char *p, int hi, int lo, unsigned int addr, unsigned int ophi, unsigned int oplo)
{
	write_word(p + hi, ophi | (addr >> 16));
	write_word(p + lo, oplo | (addr & 0xFFFF));
}

static int patch_module(SceModule2 *mod)
{
	unsigned char *base;
	unsigned int off = 0;
	int patched = 0;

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
				if ((stub[0] & 0xFC000000u) == 0x08000000u) continue;  /* already ours */

				orig = (unsigned int *)(block + OFF_ORIGSTUB);
				if (patched_modules == 0) {
					orig[0] = stub[0];
					orig[1] = stub[1];
					patch_pair(block, TRAMP_OFF_STUB_HI, TRAMP_OFF_STUB_LO, (unsigned int)orig, 0x3C190000u, 0x37390000u);
				}

				tramp = (unsigned int)block;
				stub[0] = 0x08000000u | ((tramp >> 2) & 0x03FFFFFFu);
				stub[1] = 0;
				patched = 1;
			}
		}
		off += (unsigned int)imp->len * 4u;
	}
	if (patched) {
		patched_modules++;
		lg_text("STUB PATCHED ", mod->modname, 32);
	}
	return patched;
}

static int on_module_start(SceModule2 *mod)
{
	patch_module(mod);
	return prev_handler ? prev_handler(mod) : 0;
}

int module_start(SceSize args, void *argp)
{
	SceUID uid;
	int i, n;
	unsigned int real_open, real_write, real_close;
	int n_write = -1, n_close = -1;
	char *p;
	unsigned int *wstub, *cstub;

	(void)args; (void)argp;

	lg_s("=== P2CN patch v53 (self-reporting trampoline) ===");

	real_open  = sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	real_write = sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoWrite);
	real_close = sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoClose);
	lg_hex("real_open=", real_open);
	lg_hex("real_write=", real_write);
	lg_hex("real_close=", real_close);

	n_write = sceKernelQuerySystemCall((void *)real_write);
	n_close = sceKernelQuerySystemCall((void *)real_close);
	lg_hex("n_write=", (unsigned int)n_write);
	lg_hex("n_close=", (unsigned int)n_close);
	if (n_write < 0 || n_close < 0) {
		lg_s("cannot get syscall numbers - aborting");
		return 1;
	}

	uid = sceKernelAllocPartitionMemory(2, "p2cn", 0, BLOCK_SIZE, 0);
	lg_hex("uid=", (unsigned int)uid);
	if (uid < 0) return 1;
	block = (unsigned char *)sceKernelGetBlockHeadAddr(uid);
	lg_hex("block=", (unsigned int)block);
	if (!block) return 1;
	if ((unsigned int)block < 0x08800000u || (unsigned int)block >= 0x0A000000u) return 1;

	for (i = 0; i < BLOCK_SIZE; i++) block[i] = 0;
	for (i = 0; i < TRAMP_SIZE; i++) block[i] = tramp_blob[i];

	/* cn path */
	p = (char *)(block + OFF_CNPATH);
	{ const char *s = CN_CPK; for (i = 0; s[i]; i++) p[i] = s[i]; p[i] = 0; }

	/* log path + CRLF at +20 */
	p = (char *)(block + OFF_LOGPATH);
	{ const char *s = LOGFILE; for (i = 0; s[i]; i++) p[i] = s[i]; p[i] = 0; }
	p[20] = '\r';
	p[21] = '\n';

	/* synthesized syscall stubs */
	wstub = (unsigned int *)(block + OFF_WSTUB);
	wstub[0] = 0x03E00008u;                       /* jr ra */
	wstub[1] = 0x0000000Cu | ((unsigned int)n_write << 6);

	cstub = (unsigned int *)(block + OFF_CSTUB);
	cstub[0] = 0x03E00008u;
	cstub[1] = 0x0000000Cu | ((unsigned int)n_close << 6);

	/* patch all immediates except orig_open (patched on first module hook) */
	patch_pair(block, TRAMP_OFF_PATH_HI,   TRAMP_OFF_PATH_LO,   (unsigned int)(block + OFF_CNPATH), 0x3C080000u, 0x35080000u);
	patch_pair(block, TRAMP_OFF_LOG_HI,    TRAMP_OFF_LOG_LO,    (unsigned int)(block + OFF_LOGPATH), 0x3C0C0000u, 0x358C0000u);
	patch_pair(block, TRAMP_OFF_WRITE_HI,  TRAMP_OFF_WRITE_LO,  (unsigned int)wstub, 0x3C0C0000u, 0x358C0000u);
	patch_pair(block, TRAMP_OFF_CLOSE_HI,  TRAMP_OFF_CLOSE_LO,  (unsigned int)cstub, 0x3C0F0000u, 0x35EF0000u);
	patch_pair(block, TRAMP_OFF_FDSLOT_HI, TRAMP_OFF_FDSLOT_LO, (unsigned int)(block + OFF_FDSLOT), 0x3C180000u, 0x37180000u);
	patch_pair(block, TRAMP_OFF_CNTSLOT_HI,TRAMP_OFF_CNTSLOT_LO,(unsigned int)(block + OFF_CNTSLOT), 0x3C0D0000u, 0x35AD0000u);

	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();

	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);

	{
		SceUID ids[128];
		int count = 0;
		if (sceKernelGetModuleIdList(ids, (int)sizeof(ids), &count) >= 0) {
			int k;
			for (k = 0; k < count && k < 128; k++)
				patch_module((SceModule2 *)sceKernelFindModuleByUID(ids[k]));
		}
	}

	lg_hex("patched_modules=", (unsigned int)patched_modules);
	lg_s("ready");
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_hex("STOP patched=", (unsigned int)patched_modules);
	if (block) {
		lg_text("STOP last=", (const char *)(block + OFF_CNTSLOT), 8);
	}
	return 0;
}
