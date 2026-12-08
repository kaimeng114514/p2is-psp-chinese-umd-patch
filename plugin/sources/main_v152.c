/*
 * P2CN Patch v96 - CN runtime reproduction with late allocation + jump retargeting.
 *
 * 1. No early allocation, so pspsys loads at 0x08804000.
 * 2. In the start handler: allocate a block, copy the runtime-relocated CN
 *    sections (.p2linda @ +0x69CA00, .qfont @ +0x6A05C0 image), and apply all
 *    5408 runtime differences.  Any jump/pointer whose target falls inside the
 *    section address range is retargeted to the actual block address.
 */
#include <pspkernel.h>
#include <pspiofilemgr.h>

#include "cn_port.h"
#include "cn_table_rt.h"
#include "cn_table_rt2.h"
#include "cn_data_extra5d.h"
#include "cn_data_extra5e.h"
#include "cn_data_text8.h"
#include "cn_data_extra5b.h"

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 152);
PSP_MAIN_THREAD_ATTR(0);

#define LOGFILE    "ms0:/P2CN/p2cn.log"
#define NEWFMT     "ms0:/P2CN/%s"
#define MOD_BASE   0x08804000u
#define IMG_ADDR   (MOD_BASE + CN_IMG_BASE)     /* 0x08EA0A00 */
#define IMG_END    (IMG_ADDR + CN_IMG_SIZE)     /* 0x08EACC20 */
#define IMG_ALLOC  0x10000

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
static unsigned char *img;
static int installed, busy;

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
static int patch_path(SceModule2 *m)
{
	unsigned char *seg = (unsigned char *)m->segmentaddr[0];
	unsigned int len = m->segmentsize[0];
	int off, patched = 0;
	unsigned int scan = 0;
	if (!seg || !len) return 0;
	while ((off = seg_find(seg + scan, len - scan, "pack/%s", 7)) >= 0) {
		unsigned int s = scan + (unsigned int)off;
		while (s > 0 && seg[s - 1] != 0) s--;
		{
			const char *np = NEWFMT;
			unsigned int i;
			for (i = 0; np[i]; i++) seg[s + i] = (unsigned char)np[i];
			seg[s + i] = 0;
		}
		lg_hex("fmt_off=", (unsigned int)(seg + s));
		patched++;
		break;
	}
	return patched;
}

static unsigned int retarget(unsigned int word, unsigned int shift)
{
	/* shift = actual_block - IMG_ADDR ; retarget j/jal and pointer data */
	unsigned int op = word >> 26;
	if (op == 2 || op == 3) {
		unsigned int tgt = (word & 0x03FFFFFFu) << 2;
		unsigned int full = 0x08000000u | tgt;   /* all targets are in 0x08xxxxxx */
		if (full >= IMG_ADDR && full < IMG_END) {
			unsigned int nt = full + shift;
			unsigned int nw = (word & 0xFC000000u) | (((nt & 0x0FFFFFFFu) >> 2) & 0x03FFFFFFu);
			return nw;
		}
		return word;
	}
	if (word >= IMG_ADDR && word < IMG_END) {
		return word + shift;
	}
	return word;
}

static int port_cn_runtime(unsigned int base)
{
	int i, n = 0;
	unsigned int shift;
	if (base != MOD_BASE) {
		lg_hex("base_mismatch=", base);
		return 0;
	}
	{
		SceUID uid = sceKernelAllocPartitionMemory(2, "p2cnp", 0, IMG_ALLOC, 0);
		lg_hex("img_uid=", (unsigned int)uid);
		if (uid < 0) return 0;
		img = (unsigned char *)sceKernelGetBlockHeadAddr(uid);
	}
	lg_hex("img_block=", (unsigned int)img);
	shift = (unsigned int)img - IMG_ADDR;
	lg_hex("shift=", shift);
	lg_s("copy_start");
	for (i = 0; i < CN_IMG_SIZE; i++) img[i] = cn_img[i];
	lg_s("copy_done");
	/* stage 1: code (text) diffs only */
	for (i = 0; i < CN_DIFF_COUNT; i++) {
		unsigned int off = cn_diff_off[i];
		if (off < 0x391C1Cu) {
			*(volatile unsigned int *)(base + off) = retarget(cn_diff_val[i], shift);
			n++;
		}
	}
	lg_hex("text_words=", (unsigned int)n);
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_s("text_flushed");
	/* stage 2: only the CN codetable region in .rodata (0x2000 bytes) */
	{
		unsigned char *dst = (unsigned char *)(base + 0x3D246Cu);
		if (CN_TABLE_RT2_SIZE > CN_TABLE_RT_SIZE) {
			for (i = 0; i < (int)CN_TABLE_RT2_SIZE; i++) dst[i] = cn_table_rt2[i];
		} else {
			for (i = 0; i < CN_TABLE_RT_SIZE; i++) dst[i] = cn_table_rt[i];
		}
		{
			int k3, j3;
			for (k3 = 0; k3 < CN_EXTRA5D_RUNS; k3++) {
				unsigned char *d8 = (unsigned char *)(base + cn_extra5d_run[k3][0]);
				const unsigned char *s8 = cn_extra5d_blob + cn_extra5d_run[k3][2];
				for (j3 = 0; j3 < (int)cn_extra5d_run[k3][1]; j3++) d8[j3] = s8[j3];
			}
			lg_hex("extra5d=", (unsigned int)CN_EXTRA5D_RUNS);
		{
			int k5, j5;
			for (k5 = 0; k5 < CN_EXTRA5E_RUNS; k5++) {
				unsigned char *d10 = (unsigned char *)(base + cn_extra5e_run[k5][0]);
				const unsigned char *s10 = cn_extra5e_blob + cn_extra5e_run[k5][2];
				for (j5 = 0; j5 < (int)cn_extra5e_run[k5][1]; j5++) d10[j5] = s10[j5];
			}
			lg_hex("extra5e=", (unsigned int)CN_EXTRA5E_RUNS);
		}
		}
		{
			volatile unsigned int *d9 = (volatile unsigned int *)(base + 0x41608Cu);
			lg_hex("v41608C_old=", *d9);
			*d9 = 0x00003C00u;
			lg_hex("v41608C_new=", *d9);
			/* in-place: replace JP はい (0x4AB10C) with CN 是 code */
			{
				volatile unsigned char *t9 = (volatile unsigned char *)(base + 0x4AB10Cu);
				t9[0] = 0x0B; t9[1] = 0xA5; t9[2] = 0xFF; t9[3] = 0x03;
				lg_hex("yes_old=", 0);
			}
		}
		lg_hex("table_at=", (unsigned int)dst);
		lg_hex("table_sz=", (unsigned int)CN_TABLE_RT2_SIZE);
		{
			int k, j;
			for (k = 0; k < CN_DATA_RUNS; k++) {
				unsigned char *dst3 = (unsigned char *)(base + cn_data_run[k][0]);
				const unsigned char *src3 = cn_data_blob + cn_data_run[k][2];
				for (j = 0; j < (int)cn_data_run[k][1]; j++) dst3[j] = src3[j];
			}
			lg_hex("data_runs=", (unsigned int)CN_DATA_RUNS);
			lg_hex("data_bytes=", (unsigned int)CN_DATA_BLOB_SIZE);
			for (k = 0; k < CN_EXTRA5B_RUNS; k++) {
				unsigned char *dst4 = (unsigned char *)(base + cn_extra5b_run[k][0]);
				const unsigned char *src4 = cn_extra5b_blob + cn_extra5b_run[k][2];
				for (j = 0; j < (int)cn_extra5b_run[k][1]; j++) dst4[j] = src4[j];
			}
			lg_hex("extra5b=", (unsigned int)CN_EXTRA5B_RUNS);
		{
			/* hook the unique return of the game's memset (VMA 0x36C53C):
			   after zeroing, if a0 == savedata param struct, set language = 11 */
			unsigned int param = base + 0x4C525Cu;      /* SceUtilitySavedataParam base */
			unsigned int mret  = base + 0x36C53Cu;      /* memset: jr ra */
			volatile unsigned int *hk = (volatile unsigned int *)((unsigned int)img + 0xE500u);
			hk[0] = 0x3C080000u | ((param >> 16) & 0xFFFFu);   /* lui t0,hi(param) */
			hk[1] = 0x35080000u | (param & 0xFFFFu);           /* ori t0,t0,lo */
			hk[2] = 0x14880003u;                               /* bne a0,t0,skip */
			hk[3] = 0x00000000u;
			hk[4] = 0x2409000Bu;                               /* li t1,11 (CHS) */
			hk[5] = 0xAC890004u;                               /* sw t1,4(a0) */
			hk[6] = 0x03E00008u;                               /* jr ra */
			hk[7] = 0x00000000u;
			{
				unsigned int orig3 = base + 0x20630u;
				unsigned int c1 = base + 0x654464u;
				unsigned int c2 = base + 0x6544E4u;
				volatile unsigned int *hx = (volatile unsigned int *)((unsigned int)img + 0xED00u);
				hx[0] = 0x3C080000u | ((c1 >> 16) & 0xFFFFu);
				hx[1] = 0x35080000u | (c1 & 0xFFFFu);
				hx[2] = 0x1488000Bu;
				hx[3] = 0x00000000u;
				hx[4] = 0x8C890000u;
				hx[5] = 0x3C0A2201u;
				hx[6] = 0x354A4D01u;
				hx[7] = 0x148A0014u;
				hx[8] = 0x00000000u;
				hx[9] = 0x3C0903FFu;
				hx[10] = 0x3529A50Bu;
				hx[11] = 0xAC890000u;
				hx[12] = 0x08000000u | (((orig3 + 112u) >> 2) & 0x03FFFFFFu);
				hx[13] = 0x00000000u;
				hx[14] = 0x3C080000u | ((c2 >> 16) & 0xFFFFu);
				hx[15] = 0x35080000u | (c2 & 0xFFFFu);
				hx[16] = 0x1488000Bu;
				hx[17] = 0x00000000u;
				hx[18] = 0x8C890000u;
				hx[19] = 0x3C0A2201u;
				hx[20] = 0x354A2201u;
				hx[21] = 0x148A0006u;
				hx[22] = 0x00000000u;
				hx[23] = 0x3C0903FFu;
				hx[24] = 0x3529DB0Eu;
				hx[25] = 0xAC890000u;
				hx[26] = 0x08000000u | (((orig3 + 112u) >> 2) & 0x03FFFFFFu);
				hx[27] = 0x00000000u;
				hx[28] = *(volatile unsigned int *)orig3;
				hx[29] = 0x08000000u | (((orig3 + 4u) >> 2) & 0x03FFFFFFu);
				hx[30] = 0x00000000u;
				*(volatile unsigned int *)orig3 = 0x08000000u | (((unsigned int)hx >> 2) & 0x03FFFFFFu);
				lg_hex("txtfix2=", (unsigned int)hx);
			}
			/* record draw page values at 0x8F6C */
			{
				unsigned int hookv = (unsigned int)img + 0x3BC0u;   /* .qfont hook entry */
				unsigned int scr4 = (unsigned int)img + 0xFD00u;
				volatile unsigned int *hr = (volatile unsigned int *)((unsigned int)img + 0xEE00u);
				hr[0] = 0x8C880000u;                              /* lw t0,0(a0) page */
				hr[1] = 0x8C890004u;                              /* lw t1,4(a0) index */
				hr[2] = 0x3C0A0000u | ((scr4 >> 16) & 0xFFFFu);   /* lui t2 */
				hr[3] = 0x354A0000u | (scr4 & 0xFFFFu);           /* ori t2 */
				hr[4] = 0x8D4B0000u;                              /* lw t3,0(t2) */
				hr[5] = 0x316B003Fu;                              /* andi t3,0x3F */
				hr[6] = 0x000B6100u;                              /* sll t4,t3,4 */
				hr[7] = 0x018A6021u;                              /* addu t4,t4,t2 */
				hr[8] = 0xAD880010u;                              /* sw t0,0x10(t4) */
				hr[9] = 0xAD890014u;                              /* sw t1,0x14(t4) */
				hr[10] = 0x256B0001u;                             /* addiu t3,1 */
				hr[11] = 0x316B003Fu;                             /* andi t3,0x3F */
				hr[12] = 0xAD4B0000u;                             /* sw t3,0(t2) */
				hr[13] = 0x3C0F0000u | ((hookv >> 16) & 0xFFFFu); /* lui t7,hi(hook) */
				hr[14] = 0x35EF0000u | (hookv & 0xFFFFu);         /* ori t7 */
				hr[15] = 0x01E00008u;                             /* jr t7 */
				hr[16] = 0x00000000u;
				*(volatile unsigned int *)(scr4) = 0;
				*(volatile unsigned int *)(base + 0x8F6Cu) =
					0x08000000u | (((unsigned int)hr >> 2) & 0x03FFFFFFu);
				lg_hex("pagerec=", (unsigned int)hr);
			}
			sceKernelDcacheWritebackAll();
			sceKernelIcacheInvalidateAll();
			*(volatile unsigned int *)mret = 0x08000000u | (((unsigned int)hk >> 2) & 0x03FFFFFFu);
			sceKernelIcacheInvalidateAll();
			lg_hex("memset_ret=", mret);
			lg_hex("param=", param);
		}
		}
	}
	lg_hex("all_words=", (unsigned int)n);
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_s("all_flushed");
	return n;
}

static int on_module_start(SceModule2 *mod)
{
	if (mod && k_streq(mod->modname, "pspsys") && !installed) {
		unsigned int base = mod->text_addr;
		if (!base && mod->entry_addr) base = mod->entry_addr - 0x108u;
		lg_s("pspsys handler");
		lg_hex("text=", base);
		lg_hex("fmt=", (unsigned int)patch_path(mod));
		if (base) {
			lg_hex("port=", (unsigned int)port_cn_runtime(base));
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
	lg_s("=== P2CN patch v152 (+ draw page recorder) ===");
	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_s("handler set");
	return 0;
}
int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	return 0;
}
