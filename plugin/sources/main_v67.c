/*
 * P2CN Patch v66 - patch pspsys's sceIoOpen import stub directly from the
 * module-start callback (text_addr is available there, verified by v64/v65),
 * with before/after logging so we can tell whether the loader overwrites it.
 */
#include <pspkernel.h>
#include <pspiofilemgr.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 67);
PSP_MAIN_THREAD_ATTR(0);

#define LOGFILE   "ms0:/P2CN/p2cn.log"
#define CN_CPK    "ms0:/P2CN/P2PT_ALL.cpk"
#define STUB_OFF  0x391CD4u
#define BLOCK_SIZE 0x400
#define OFF_PATH   0x200
#define OFF_STUB   0x280
#define OFF_CALLS  0x290
#define OFF_REDIR  0x294
#define OFF_LPATH  0x2C0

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
extern SceUID sceKernelAllocPartitionMemory(int partition, const char *name, int type, SceSize size, void *addr);
extern void *sceKernelGetBlockHeadAddr(SceUID uid);

static STMOD_HANDLER prev_handler;
static unsigned char *block;
static int patched;
static int busy;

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
static const unsigned char tramp_blob[] = {
	0x00, 0x00, 0x08, 0x3c, 0x00, 0x00, 0x08, 0x35, 0x00, 0x00, 0x19, 0x3c,
	0x00, 0x00, 0x39, 0x37, 0x00, 0x00, 0x0c, 0x3c, 0x00, 0x00, 0x8c, 0x35,
	0x00, 0x00, 0x0e, 0x3c, 0x00, 0x00, 0xce, 0x35, 0x00, 0x00, 0x18, 0x3c,
	0x00, 0x00, 0x18, 0x37, 0x00, 0x00, 0x8d, 0x8d, 0x01, 0x00, 0xad, 0x25,
	0x00, 0x00, 0x8d, 0xad, 0x39, 0x00, 0x80, 0x10, 0x00, 0x00, 0x00, 0x00,
	0x25, 0x68, 0x80, 0x00, 0x3f, 0x00, 0x0f, 0x24, 0x00, 0x00, 0xab, 0x91,
	0x00, 0x00, 0xcb, 0xa1, 0x07, 0x00, 0x0b, 0x10, 0x00, 0x00, 0x00, 0x00,
	0x01, 0x00, 0xad, 0x25, 0x01, 0x00, 0xce, 0x25, 0xff, 0xff, 0xef, 0x25,
	0xf8, 0xff, 0x0f, 0x14, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xc0, 0xa1,
	0x25, 0x48, 0x80, 0x00, 0x00, 0x00, 0x2a, 0x91, 0x29, 0x00, 0x0a, 0x10,
	0x00, 0x00, 0x00, 0x00, 0x50, 0x00, 0x0b, 0x24, 0x23, 0x00, 0x4b, 0x15,
	0x00, 0x00, 0x00, 0x00, 0x01, 0x00, 0x2a, 0x91, 0x32, 0x00, 0x0b, 0x24,
	0x1f, 0x00, 0x4b, 0x15, 0x00, 0x00, 0x00, 0x00, 0x02, 0x00, 0x2a, 0x91,
	0x50, 0x00, 0x0b, 0x24, 0x1b, 0x00, 0x4b, 0x15, 0x00, 0x00, 0x00, 0x00,
	0x03, 0x00, 0x2a, 0x91, 0x54, 0x00, 0x0b, 0x24, 0x17, 0x00, 0x4b, 0x15,
	0x00, 0x00, 0x00, 0x00, 0x04, 0x00, 0x2a, 0x91, 0x5f, 0x00, 0x0b, 0x24,
	0x13, 0x00, 0x4b, 0x15, 0x00, 0x00, 0x00, 0x00, 0x05, 0x00, 0x2a, 0x91,
	0x41, 0x00, 0x0b, 0x24, 0x0f, 0x00, 0x4b, 0x15, 0x00, 0x00, 0x00, 0x00,
	0x06, 0x00, 0x2a, 0x91, 0x4c, 0x00, 0x0b, 0x24, 0x0b, 0x00, 0x4b, 0x15,
	0x00, 0x00, 0x00, 0x00, 0x07, 0x00, 0x2a, 0x91, 0x4c, 0x00, 0x0b, 0x24,
	0x07, 0x00, 0x4b, 0x15, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x0d, 0x8f,
	0x01, 0x00, 0xad, 0x25, 0x00, 0x00, 0x0d, 0xaf, 0x25, 0x20, 0x00, 0x01,
	0x04, 0x00, 0x00, 0x10, 0x00, 0x00, 0x00, 0x00, 0x01, 0x00, 0x29, 0x25,
	0xd6, 0xff, 0x00, 0x10, 0x00, 0x00, 0x00, 0x00, 0x08, 0x00, 0x20, 0x03,
	0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
	0x00, 0x00, 0x00, 0x00
};

static void setup_block(void)
{
	int i;
	unsigned int tramp;
	unsigned char *orig;
	for (i = 0; i < BLOCK_SIZE; i++) block[i] = 0;
	for (i = 0; i < (int)sizeof(tramp_blob); i++) block[i] = tramp_blob[i];
	{
		const char *s = CN_CPK;
		char *p = (char *)(block + OFF_PATH);
		for (i = 0; s[i]; i++) p[i] = s[i];
		p[i] = 0;
	}
	tramp = (unsigned int)block;
	orig = block + OFF_STUB;
	patch_addr(block, 0, 4, (unsigned int)(block + OFF_PATH), 0x3C080000u, 0x35080000u);
	patch_addr(block, 8, 12, (unsigned int)orig, 0x3C190000u, 0x37390000u);
	patch_addr(block, 16, 20, (unsigned int)(block + OFF_CALLS), 0x3C0C0000u, 0x358C0000u);
	patch_addr(block, 24, 28, (unsigned int)(block + OFF_LPATH), 0x3C0E0000u, 0x35CE0000u);
	patch_addr(block, 32, 36, (unsigned int)(block + OFF_REDIR), 0x3C180000u, 0x37180000u);
	(void)tramp;
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
}

static int patch_stub(SceModule2 *mod, const char *tag)
{
	unsigned int base, stub_addr;
	volatile unsigned int *stub;
	unsigned int *orig;
	unsigned int tramp = (unsigned int)block;
	if (!mod) return 0;
	base = mod->text_addr;
	if (!base && mod->entry_addr) base = mod->entry_addr - 0x108u;
	if (!base) { lg_s("no base"); return 0; }
	stub_addr = base + STUB_OFF;
	stub = (volatile unsigned int *)stub_addr;
	lg_s(tag);
	lg_hex("s_addr=", stub_addr);
	lg_hex("s_w0=", stub[0]);
	lg_hex("s_w1=", stub[1]);
	if (stub[0] == (0x08000000u | ((tramp >> 2) & 0x03FFFFFFu)) && stub[1] == 0) {
		lg_s("already patched");
		return 0;
	}
	if (stub[0] != 0x03E00008u || (stub[1] & 0x3Fu) != 0x0Cu) { lg_s("sig mismatch"); return 0; }
	orig = (unsigned int *)(block + OFF_STUB);
	orig[0] = stub[0];
	orig[1] = stub[1];
	stub[0] = 0x08000000u | ((tramp >> 2) & 0x03FFFFFFu);
	stub[1] = 0;
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_hex("s_patched=", stub_addr);
	patched = 1;
	return 1;
}

static int on_module_start(SceModule2 *mod)
{
	if (mod) {
		char nm[28];
		int i;
		for (i = 0; i < 27 && mod->modname[i]; i++) nm[i] = mod->modname[i];
		nm[i] = 0;
		lg_text("mod ", nm, 28);
	}
	if (!patched) {
		SceModule2 *pm = (SceModule2 *)sceKernelFindModuleByName("pspsys");
		if (pm) {
			lg_text("try patch ", pm->modname, 27);
			lg_hex("tp_text=", pm->text_addr);
			patch_stub(pm, "retry patch");
		}
	}
	return prev_handler ? prev_handler(mod) : 0;
}

int module_start(SceSize args, void *argp)
{
	SceUID uid;
	(void)args; (void)argp;
	lg_s("=== P2CN patch v67 (retry stub patch) ===");
	uid = sceKernelAllocPartitionMemory(2, "p2cn", 0, BLOCK_SIZE, 0);
	lg_hex("uid=", (unsigned int)uid);
	if (uid < 0) return 1;
	block = (unsigned char *)sceKernelGetBlockHeadAddr(uid);
	lg_hex("block=", (unsigned int)block);
	if (!block) return 1;
	setup_block();
	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_s("handler set");
	lg_s("ready");
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	if (block) {
		lg_hex("stop calls=", *(volatile unsigned int *)(block + OFF_CALLS));
		lg_hex("stop redir=", *(volatile unsigned int *)(block + OFF_REDIR));
	}
	lg_hex("stop patched=", (unsigned int)patched);
	return 0;
}
