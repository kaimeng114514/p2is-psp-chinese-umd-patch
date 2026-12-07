/*
 * P2CN Patch v70 - port the CN EBOOT's .qfont texture substitution to the
 * retail UMD EBOOT.
 *
 * Layout of the injected block (same relative layout as the CN build so the
 * internal bal-relative data pointer keeps working):
 *   0x0000  .qfont.text code (0x4F0)
 *   0x04F0  .qfont.data table (0x60) - 13 caller return addresses, filled here
 *   0x0550  MIG glyph page (0x8100)
 *
 * At pspsys start (before its entry runs):
 *   1. rebase the jal/j inside the hook code to runtime addresses;
 *   2. fill the 13 caller slots with base + VMA;
 *   3. replace the 13 `jal draw_function` call sites with `jal hook`.
 *
 * The v69 CPK path-string patch is kept.
 */
#include <pspkernel.h>
#include <pspiofilemgr.h>

#include "qfont_blob.h"

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 81);
PSP_MAIN_THREAD_ATTR(0);

#define LOGFILE  "ms0:/P2CN/p2cn.log"
#define NEWFMT   "ms0:/P2CN/%s"
#define BLOCK_SIZE 0x9000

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
extern void sceKernelDcacheWritebackAll(void);
extern void sceKernelIcacheInvalidateAll(void);

static STMOD_HANDLER prev_handler;
static unsigned char *block;
static int installed;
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
static int seg_find(unsigned char *s, unsigned int len, const char *pat, unsigned int plen)
{
	unsigned int i;
	for (i = 0; i + plen <= len; i++) {
		unsigned int j;
		for (j = 0; j < plen; j++) if (s[i + j] != (unsigned char)pat[j]) break;
		if (j == plen) return (int)i;
	}
	return -1;
}

/* 1) CPK path format-string patch (v69) */
static int patch_path_strings(SceModule2 *m)
{
	unsigned char *seg[2];
	unsigned int len[2];
	int k, patched = 0;
	seg[0] = (unsigned char *)m->segmentaddr[0];
	len[0] = m->segmentsize[0];
	seg[1] = (unsigned char *)m->segmentaddr[1];
	len[1] = m->segmentsize[1];
	for (k = 0; k < 2; k++) {
		int off;
		unsigned int scan = 0;
		if (!seg[k] || !len[k]) continue;
		while ((off = seg_find(seg[k] + scan, len[k] - scan, "pack/%s", 7)) >= 0) {
			unsigned int s = scan + (unsigned int)off;
			while (s > 0 && seg[k][s - 1] != 0) s--;
			{
				const char *np = NEWFMT;
				unsigned int i;
				for (i = 0; np[i]; i++) seg[k][s + i] = (unsigned char)np[i];
				seg[k][s + i] = 0;
			}
			lg_hex("fmt_off=", (unsigned int)(seg[k] + s));
			patched++;
			scan = s + 4;
			break;
		}
	}
	return patched;
}

/* 2) install the qfont hook block and patch the 13 call sites */
static int install_qfont(unsigned int base)
{
	unsigned int *slots;
	int i, n = 0;
	if (!block) return 0;
	slots = (unsigned int *)(block + QFONT_TABLE_OFF);
	/* rebase absolute branches inside the hook code */
	for (i = 0; i < QFONT_REBASE_COUNT; i++) {
		unsigned int off = qfont_rebase[2 * i];
		unsigned int tgt = qfont_rebase[2 * i + 1];
		unsigned int w = *(volatile unsigned int *)(block + off);
		unsigned int op = w >> 26;
		unsigned int nw;
		if (op == 3) nw = 0x0C000000u | (((base + tgt) >> 2) & 0x03FFFFFFu);
		else if (op == 2) nw = 0x08000000u | (((base + tgt) >> 2) & 0x03FFFFFFu);
		else continue;
		*(volatile unsigned int *)(block + off) = nw;
	}
	/* fill the 13 caller return-address slots (base + VMA) */
	for (i = 0; i < 13; i++) slots[i] = base + qfont_slots[i];
	/* replace the 13 call sites (slot - 8) with jal <hook> */
	for (i = 0; i < 13; i++) {
		unsigned int site = base + qfont_slots[i] - 8u;
		unsigned int *p = (unsigned int *)site;
		unsigned int old = *p;
		*p = 0x0C000000u | (((unsigned int)block >> 2) & 0x03FFFFFFu);
		if (i == 0) lg_hex("site0_old=", old);
		n++;
	}
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_hex("hook=", (unsigned int)block);
	lg_hex("sites=", (unsigned int)n);
	return n;
}

static int on_module_start(SceModule2 *mod)
{
	if (mod && k_streq(mod->modname, "pspsys") && !installed) {
		unsigned int base = mod->text_addr;
		if (!base && mod->entry_addr) base = mod->entry_addr - 0x108u;
		lg_s("pspsys handler");
		lg_hex("text=", base);
		lg_hex("fmt=", (unsigned int)patch_path_strings(mod));
		if (base) {
			/* v72: patch only the first call site */
			{
				unsigned int *slots = (unsigned int *)(block + QFONT_TABLE_OFF);
				unsigned int site = base + qfont_slots[0] - 8u;
				unsigned int *p = (unsigned int *)site;
				/* fill slots/rebase so the hook is consistent */
				int i;
				for (i = 0; i < 13; i++) slots[i] = base + qfont_slots[i];
				for (i = 0; i < QFONT_REBASE_COUNT; i++) {
					unsigned int off = qfont_rebase[2 * i];
					unsigned int tgt = qfont_rebase[2 * i + 1];
					unsigned int w = *(volatile unsigned int *)(block + off);
					unsigned int op = w >> 26;
					unsigned int nw;
					if (op == 3) nw = 0x0C000000u | (((base + tgt) >> 2) & 0x03FFFFFFu);
					else if (op == 2) nw = 0x08000000u | (((base + tgt) >> 2) & 0x03FFFFFFu);
					else continue;
					*(volatile unsigned int *)(block + off) = nw;
				}
				{
					unsigned int *d = (unsigned int *)(block + 0x8700u);
					unsigned int hook = (unsigned int)block;
					unsigned int orig = base + 0x8F6Cu;
					d[0] = 0x8C880000u;
					d[1] = 0x2409002Du;
					d[2] = 0x15090003u;
					d[3] = 0x00000000u;
					d[4] = 0x08000000u | ((hook >> 2) & 0x03FFFFFFu);
					d[5] = 0x00000000u;
					d[6] = 0x3C190000u | ((orig >> 16) & 0xFFFFu);
					d[7] = 0x37390000u | (orig & 0xFFFFu);
					d[8] = 0x03200008u;
					d[9] = 0x00000000u;
					lg_hex("disp_old=", *p);
					*p = 0x0C000000u | (((unsigned int)d >> 2) & 0x03FFFFFFu);
					lg_hex("disp_new=", *p);
				}
				sceKernelDcacheWritebackAll();
				sceKernelIcacheInvalidateAll();
			}
			installed = 1;
		} else {
			lg_s("no base");
		}
	}
	return prev_handler ? prev_handler(mod) : 0;
}

int module_start(SceSize args, void *argp)
{
	SceUID uid;
	int i;
	(void)args; (void)argp;
	if (busy) return 0;
	busy = 1;
	lg_s("=== P2CN patch v81 (thin dispatch, id45) ===");
	uid = sceKernelAllocPartitionMemory(2, "p2cnq", 0, BLOCK_SIZE, 0);
	lg_hex("uid=", (unsigned int)uid);
	if (uid >= 0) {
		block = (unsigned char *)sceKernelGetBlockHeadAddr(uid);
		lg_hex("block=", (unsigned int)block);
		if (block) {
			for (i = 0; i < QFONT_BLOB_SIZE; i++) block[i] = qfont_blob[i];
			sceKernelDcacheWritebackAll();
			sceKernelIcacheInvalidateAll();
			lg_s("blob copied");
		}
	}
	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_s("handler set");
	lg_s("ready");
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_s("stopped");
	return 0;
}
