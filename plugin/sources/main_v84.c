/*
 * P2CN Patch v82 - v69 CPK path redirect + settings-menu string translation.
 *
 * The settings/config menu strings live in the retail EBOOT's data segment
 * (seg1, VMA 0x416080+) as u16 code arrays terminated by 1101 1103.
 * The CN EBOOT carries the translated codes; build_menu_patch.py pairs the
 * two tables (aligned on the EXIT item) and emits same-length replacements.
 */
#include <pspkernel.h>
#include <pspiofilemgr.h>

#include "menu_patch.h"
#include "cn_table.h"

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 84);
PSP_MAIN_THREAD_ATTR(0);

#define LOGFILE  "ms0:/P2CN/p2cn.log"
#define NEWFMT   "ms0:/P2CN/%s"
#define SEG1_VMA 0x00416080u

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
extern void sceKernelDcacheWritebackAll(void);
extern void sceKernelIcacheInvalidateAll(void);

static STMOD_HANDLER prev_handler;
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


/* the CN patch replaces the codetable (text code -> glyph id) */
#define CODETABLE_VMA 0x0041CD20u
static void apply_cn_table(unsigned int base)
{
	volatile unsigned short *dst = (volatile unsigned short *)(base + CODETABLE_VMA);
	int i;
	for (i = 0; i < CN_TABLE_SIZE / 2; i++) dst[i] = cn_table[i];
	lg_hex("cntable=", (unsigned int)dst);
	lg_hex("cntable_old0=", (unsigned int)cn_table[0]);
}

static int apply_menu_patches(unsigned int base)
{
	unsigned int seg1 = base + SEG1_VMA;
	int i, j, n = 0;
	for (i = 0; i < MENU_PATCH_COUNT; i++) {
		volatile unsigned short *dst = (volatile unsigned short *)(seg1 + menu_patch_off[i]);
		unsigned int start = menu_patch_start[i];
		unsigned int len = menu_patch_len[i];
		for (j = 0; j < (int)len; j++) dst[j] = menu_patch_codes[start + j];
		n++;
	}
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_hex("menu_patches=", (unsigned int)n);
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
			apply_cn_table(base);
			lg_hex("menu=", (unsigned int)apply_menu_patches(base));
			installed = 1;
		}
	}
	return prev_handler ? prev_handler(mod) : 0;
}

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;
	if (busy) return 0;
	busy = 1;
	lg_s("=== P2CN patch v84 (CN codetable) ===");
	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_s("handler set");
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	return 0;
}
