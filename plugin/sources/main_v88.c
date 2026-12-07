/*
 * P2CN Patch v85 - v69 CPK path redirect + .p2linda text hook port.
 *
 * The CN EBOOT detours the text-layout jump at VMA 0xD4DF8 into .p2linda,
 * a 0x298-byte hook backed by 0x391E bytes of rodata.  The hook inspects the
 * call state and conditionally redirects the layout path.
 *
 * We copy code+rodata into a block, rebase the three internal absolute jumps
 * and point the retail runtime jump at 0xD4DF8 to the block.
 */
#include <pspkernel.h>
#include <pspiofilemgr.h>

#include "p2linda_blob.h"
#include "cn_rodata_blob.h"
#include "cn_table.h"

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 88);
PSP_MAIN_THREAD_ATTR(0);

#define LOGFILE  "ms0:/P2CN/p2cn.log"
#define NEWFMT   "ms0:/P2CN/%s"
#define BLOCK_SIZE 0x4000
#define PATCH_VMA 0x000D4DF8u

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
	unsigned int ent_top;
	unsigned int ent_size;
	unsigned int stub_top;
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



#define CODETABLE_VMA 0x0041CD20u
static void apply_cn_table(unsigned int base)
{
	volatile unsigned short *dst = (volatile unsigned short *)(base + CODETABLE_VMA);
	int i;
	for (i = 0; i < CN_TABLE_SIZE / 2; i++) dst[i] = cn_table[i];
	lg_hex("cntable=", (unsigned int)dst);
}

static void copy_cn_rodata(unsigned int base)
{
	unsigned char *dst = (unsigned char *)(base + CNROD_VMA);
	int i;
	for (i = 0; i < CNROD_SIZE; i++) dst[i] = cnrod_blob[i];
	lg_hex("cnrod=", (unsigned int)dst);
}

static int install_p2linda(unsigned int base)
{
	unsigned int *p;
	int i;
	if (!block) return 0;
	for (i = 0; i < PL_BLOB_SIZE; i++) block[i] = pl_blob[i];
	for (i = 0; i < PL_JUMP_COUNT; i++) {
		unsigned int off = pl_jumps[i][0];
		unsigned int tgt = pl_jumps[i][1];
		p = (unsigned int *)(block + off);
		*p = 0x08000000u | (((base + tgt) >> 2) & 0x03FFFFFFu);
	}
	p = (unsigned int *)(base + PATCH_VMA);
	lg_hex("pl_site_old=", *p);
	*p = 0x08000000u | (((unsigned int)block >> 2) & 0x03FFFFFFu);
	lg_hex("pl_hook=", (unsigned int)block);
	lg_hex("pl_site_new=", *p);
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	return 1;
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
			apply_cn_table(base);
			copy_cn_rodata(base);
			lg_hex("p2linda=", (unsigned int)install_p2linda(base));
			installed = 1;
		}
	}
	return prev_handler ? prev_handler(mod) : 0;
}

int module_start(SceSize args, void *argp)
{
	SceUID uid;
	(void)args; (void)argp;
	if (busy) return 0;
	busy = 1;
	lg_s("=== P2CN patch v88 (rodata + codetable + p2linda) ===");
	uid = sceKernelAllocPartitionMemory(2, "p2pl", 0, BLOCK_SIZE, 0);
	lg_hex("uid=", (unsigned int)uid);
	if (uid >= 0) {
		block = (unsigned char *)sceKernelGetBlockHeadAddr(uid);
		lg_hex("block=", (unsigned int)block);
	}
	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_s("handler set");
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	return 0;
}
