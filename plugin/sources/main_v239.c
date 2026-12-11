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
#include "cn_rodata_fix.h"
#include "cn_data_rem.h"
#include "cn_fix49b800.h"
#include "cn_legend_fix.h"
#include "cn_movie_lba.h"
#include "cn_data_text8.h"
#include "cn_data_extra5b.h"

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 239);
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
			{
				int kr, jr;
				for (kr = 0; kr < CN_RODATA_FIX_RUNS; kr++) {
					unsigned char *d11 = (unsigned char *)(base + cn_rodata_fix_run[kr][0]);
					const unsigned char *s11 = cn_rodata_fix_blob + cn_rodata_fix_run[kr][2];
					for (jr = 0; jr < (int)cn_rodata_fix_run[kr][1]; jr++) d11[jr] = s11[jr];
				}
				lg_hex("rofix=", (unsigned int)CN_RODATA_FIX_RUNS);
			{
				int q8;
				volatile unsigned char *f8 = (volatile unsigned char *)(base + 0x49B800u);
				for (q8 = 0; q8 < (int)FIX49_SIZE; q8++) f8[q8] = fix49_blob[q8];
				lg_hex("fix49b=", (unsigned int)FIX49_SIZE);
			{
				int kl, jl;
				for (kl = 0; kl < CN_LEGEND_FIX_RUNS; kl++) {
					unsigned char *d13 = (unsigned char *)(base + cn_legend_fix_run[kl][0]);
					const unsigned char *s13 = cn_legend_fix_blob + cn_legend_fix_run[kl][2];
					for (jl = 0; jl < (int)cn_legend_fix_run[kl][1]; jl++) d13[jl] = s13[jl];
				}
				lg_hex("legendfix=", (unsigned int)CN_LEGEND_FIX_RUNS);
			}
			}
			}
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
			/* conservative: replace first code only, keep FFFF terminators */
			{
				volatile unsigned char *no8 = (volatile unsigned char *)(base + 0x3F9EBCu);
				volatile unsigned char *yes8 = (volatile unsigned char *)(base + 0x3F9EC4u);
				lg_hex("c_no_before=", *(volatile unsigned int *)(base + 0x3F9EBCu));
				lg_hex("c_yes_before=", *(volatile unsigned int *)(base + 0x3F9EC4u));
				/* いいえ: 0122 0122 0126 FFFF -> 0EDB FFFF FFFF FFFF */
				no8[0] = 0x0E; no8[1] = 0xDB; no8[2] = 0xFF; no8[3] = 0xFF;
				no8[4] = 0xFF; no8[5] = 0xFF; no8[6] = 0xFF; no8[7] = 0xFF;
				/* はい: 014D 0122 FFFF -> 0BA5 FFFF FFFF */
				yes8[0] = 0x0B; yes8[1] = 0xA5; yes8[2] = 0xFF; yes8[3] = 0xFF;
				yes8[4] = 0xFF; yes8[5] = 0xFF;
				lg_hex("c_no_after=", *(volatile unsigned int *)(base + 0x3F9EBCu));
				lg_hex("c_yes_after=", *(volatile unsigned int *)(base + 0x3F9EC4u));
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


/* ---- umd driver IoDevctl hook (v201) ---- */
#include <pspiofilemgr_kernel.h>

extern unsigned int sctrlHENFindDriver(const char *drv);
extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);

typedef int (*dc_fn)(PspIoDrvFileArg *, const char *, unsigned int, void *, int, void *, int);

static dc_fn d_orig;
static volatile unsigned int d_cnt;
static volatile unsigned int d_rec[32 * 5];
static int d_fd = -1, d_fi = -1;
static volatile unsigned int d_sub_n;
static volatile unsigned int d_match_n;
static volatile unsigned int d_sub[16 * 4];

static unsigned int d_offset(unsigned int indata)
{
	volatile int *p = (volatile int *)indata;
	int top = p[2], ctr = p[5], st = p[6], lst = p[7];
	if (!st) return (unsigned int)top * 2048u;
	if (ctr) return (unsigned int)top * 2048u - (unsigned int)st + 2048u;
	if (!lst) return (unsigned int)top * 2048u + (unsigned int)st;
	return (unsigned int)top * 2048u - (unsigned int)st + 2048u;
}


/* ---- probe sceMpeg_library (v237) ---- */
extern unsigned int sctrlHENFindFunction(const char *szMod, const char *szLib, unsigned int nid);
static volatile int mpl_seen;
static volatile int mpl_probed;

static void probe_mpl(void)
{
	unsigned int nids[8] = { 0x682A619Bu, 0xD8C5F121u, 0x21FF80E4u, 0x611E9E11u,
	                         0xFE246728u, 0x0E3C2E9Du, 0xB240A59Eu, 0x37295ED8u };
	const char *mods[2] = { "sceMpeg_library", "sceMpeg" };
	const char *libs[2] = { "sceMpeg", "sceMpeg_library" };
	int a, b, k;
	mpl_probed = 1;
	for (a = 0; a < 2; a++) {
		for (b = 0; b < 2; b++) {
			if (a == 1 && b == 1) continue;
			for (k = 0; k < 8; k++) {
				unsigned int f = (unsigned int)sctrlHENFindFunction(mods[a], libs[b], nids[k]);
				if (f) {
					lg_hex("pf_mod=", (unsigned int)a);
					lg_hex("pf_lib=", (unsigned int)b);
					lg_hex("pf_nid=", nids[k]);
					lg_hex("pf_addr=", f);
				}
			}
		}
	}
	lg_s("probe_done");
}


/* ---- user-mode trampolines (v239) ---- */
#define MP_FN 8
#define MP_SLOT 32          /* words per function record */
static unsigned int *mp_rec;     /* user memory: 8 * 32 words */
static unsigned int mp_stubs[MP_FN][64];
static volatile int mp_done2;

static unsigned int rd_mem(unsigned int addr) { return *(volatile unsigned int *)addr; }
static void wr_mem(unsigned int addr, unsigned int v) { *(volatile unsigned int *)addr = v; }

static void mp_log_done(void)
{
	int f;
	if (!mp_rec) return;
	for (f = 0; f < MP_FN; f++) {
		unsigned int *r = mp_rec + f * MP_SLOT;
		if (r[19] != 0) {
			lg_hex("fc_id=", (unsigned int)f);
			lg_hex("fc_a0=", r[0]);
			lg_hex("fc_a1=", r[1]);
			lg_hex("fc_a2=", r[2]);
			lg_hex("fc_a3=", r[3]);
			lg_hex("fc_ret=", r[4]);
			r[19] = 0;
		}
	}
}

/* build a user-mode trampoline at stub address; returns nothing */
static void build_stub(unsigned int stub, unsigned int rec, unsigned int id,
                       unsigned int target, unsigned int o0, unsigned int o1)
{
	unsigned int *p = (unsigned int *)stub;
	int n = 0;
	unsigned int lui_hi = (stub >> 16) & 0xFFFFu;
	unsigned int lui_lo = stub & 0xFFFFu;
	unsigned int rec_hi = (rec >> 16) & 0xFFFFu;
	unsigned int rec_lo = rec & 0xFFFFu;
	unsigned int tgt_hi = (target >> 16) & 0xFFFFu;
	unsigned int tgt_lo = target & 0xFFFFu;
	unsigned int ret_label;
	int ret_idx;

	(void)lui_hi; (void)lui_lo;
	/* addiu sp,sp,-40 */
	p[n++] = 0x27BD0000u | (unsigned int)(-40 & 0xFFFF);
	/* sw ra,36(sp); sw a0..a3 */
	p[n++] = 0xAFBF0024u;
	p[n++] = 0xAFA40020u;
	p[n++] = 0xAFA5001Cu;
	p[n++] = 0xAFA60018u;
	p[n++] = 0xAFA70014u;
	/* store args into record: lui t0,hi(rec); ori t0,t0,lo(rec) */
	p[n++] = 0x3C080000u | rec_hi;
	p[n++] = 0x35080000u | rec_lo;
	p[n++] = 0xAD040000u;      /* sw a0,0(t0) */
	p[n++] = 0xAD050004u;      /* sw a1,4(t0) */
	p[n++] = 0xAD060008u;      /* sw a2,8(t0) */
	p[n++] = 0xAD07000Cu;      /* sw a3,12(t0) */
	/* set ra = ret_label (patched after layout) */
	ret_idx = n;
	p[n++] = 0;                /* lui t1,hi(ret) placeholder */
	p[n++] = 0;                /* ori t1,t1,lo(ret) placeholder */
	p[n++] = 0x00000000u | (9 << 21) | (31 << 11) | 0x21u;   /* move ra,t1 */
	/* original first two instructions */
	p[n++] = o0;
	p[n++] = o1;
	/* jump to target via t9 */
	p[n++] = 0x3C190000u | tgt_hi;
	p[n++] = 0x37390000u | tgt_lo;
	p[n++] = 0x03200008u;      /* jr t9 */
	p[n++] = 0x00000000u;      /* nop */
	ret_label = stub + n * 4;
	/* label: store v0 + done flag */
	p[n++] = 0x3C080000u | rec_hi;
	p[n++] = 0x35080000u | rec_lo;
	p[n++] = 0xAD020010u;      /* sw v0,16(t0) */
	p[n++] = 0x24090001u;      /* addiu t1,zero,1 */
	p[n++] = 0xAD09004Cu;      /* sw t1,76(t0)  -> slot[19]? use offset 19*4 */
	p[n++] = 0xAFBF0024u;      /* lw ra,36(sp) */
	p[n++] = 0x27BD0028u;      /* addiu sp,sp,40 */
	p[n++] = 0x03E00008u;      /* jr ra */
	p[n++] = 0x00000000u;

	/* patch ret label into slot ret_idx/ret_idx+1 */
	p[ret_idx] = 0x3C090000u | ((ret_label >> 16) & 0xFFFFu);
	p[ret_idx + 1] = 0x35290000u | (ret_label & 0xFFFFu);

	/* stash id marker + done flag offsets in record: use slot[5]=id, slot[19]=done */
	wr_mem(rec + 5 * 4, id);
	wr_mem(rec + 19 * 4, 0);
}

static void install_mp3(void)
{
	unsigned int nids[8] = { 0x682A619Bu, 0xD8C5F121u, 0x21FF80E4u, 0x611E9E11u,
	                         0xFE246728u, 0x0E3C2E9Du, 0xB240A59Eu, 0x37295ED8u };
	SceUID uid;
	unsigned int base;
	int f;
	mp_done2 = 1;
	uid = sceKernelAllocPartitionMemory(2, "mpbuf", 0, MP_FN * MP_SLOT * 4 + 0x400, 0);
	if (uid < 0) { lg_hex("mp_alloc_fail=", (unsigned int)uid); return; }
	base = (unsigned int)sceKernelGetBlockHeadAddr(uid);
	lg_hex("mp_base=", base);
	mp_rec = (unsigned int *)base;
	for (f = 0; f < MP_FN * MP_SLOT; f++) mp_rec[f] = 0;
	for (f = 0; f < MP_FN; f++) {
		unsigned int fn = (unsigned int)sctrlHENFindFunction("sceMpeg_library", "sceMpeg", nids[f]);
		unsigned int o0, o1, stub;
		if (!fn) { lg_hex("mf_miss=", nids[f]); continue; }
		stub = base + 0x400 + f * 0x100;
		o0 = rd_mem(fn); o1 = rd_mem(fn + 4);
		build_stub(stub, base + f * MP_SLOT * 4, (unsigned int)f, fn + 8, o0, o1);
		wr_mem(fn, 0x08000000u | ((stub >> 2) & 0x03FFFFFFu));
		wr_mem(fn + 4, 0);
		lg_hex("mf_hook=", fn);
	}
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_s("mp3_installed");
}

static int cn_umd_devctl(PspIoDrvFileArg *arg, const char *devname, unsigned int cmd,
                         void *indata, int inlen, void *outdata, int outlen)
{
	int ret;
	unsigned int n;
	if (!d_orig) return -1;
	ret = d_orig(arg, devname, cmd, indata, inlen, outdata, outlen);
	n = d_cnt;
	if (n < 32) {
		d_rec[n * 5 + 0] = cmd;
		d_rec[n * 5 + 1] = (unsigned int)indata;
		d_rec[n * 5 + 2] = (unsigned int)outdata;
		d_rec[n * 5 + 3] = (unsigned int)outlen;
		d_rec[n * 5 + 4] = indata ? d_offset((unsigned int)indata) : 0;
		d_cnt = n + 1;
	}
	if (ret >= 0 && indata && outdata && outlen > 0 &&
	    (cmd == 0x01E380C0u || cmd == 0x01F200A1u || cmd == 0x01F200A2u)) {
		unsigned int off = d_offset((unsigned int)indata);
		int i;
		for (i = 0; i < CN_MOVIE_LBA_N; i++) {
			unsigned int s = cn_lba_top[i] * 2048u;
			unsigned int e = s + cn_lba_size[i];
			if (off >= s && off < e) {
				if (mpl_seen && !mp_done2) install_mp3();
				mp_log_done();
				d_match_n++;
				unsigned int rel = off - s, want = (unsigned int)outlen;
				if (rel + want > cn_lba_size[i]) want = cn_lba_size[i] - rel;
				if (d_fi != i || d_fd < 0) {
					char path[40];
					const char *pre = "ms0:/P2CN/movie/";
					const char *nm = cn_lba_name[i];
					int k = 0, j;
					for (j = 0; pre[j]; j++) path[k++] = pre[j];
					for (j = 0; nm[j]; j++) path[k++] = nm[j];
					path[k] = 0;
					if (d_fd >= 0) sceIoClose(d_fd);
					d_fd = sceIoOpen(path, 1, 0);
					d_fi = i;
				}
				if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);
					/* keep the driver's original return value: partial reads
					   beyond the movie end must not shorten the reported size */
					if (d_sub_n < 16) {
						d_sub[d_sub_n * 4 + 0] = (unsigned int)i;
						d_sub[d_sub_n * 4 + 1] = rel;
						d_sub[d_sub_n * 4 + 2] = (unsigned int)got;
						d_sub[d_sub_n * 4 + 3] = (unsigned int)d_fd;
						d_sub_n++;
					}
				} else if (d_sub_n < 16) {
					d_sub[d_sub_n * 4 + 0] = (unsigned int)i;
					d_sub[d_sub_n * 4 + 1] = (unsigned int)d_fd;
					d_sub[d_sub_n * 4 + 2] = 0xFFFFFFFFu;
					d_sub[d_sub_n * 4 + 3] = 0;
					d_sub_n++;
				}
				sceKernelDcacheWritebackAll();
				break;
			}
		}
	}
	return ret;
}

static int hook_umd_driver(void)
{
	PspIoDrv *drv = (PspIoDrv *)sctrlHENFindDriver("umd");
	lg_hex("u_drv=", (unsigned int)drv);
	if (!drv || !drv->funcs) return -1;
	lg_hex("u_devctl=", (unsigned int)drv->funcs->IoDevctl);
	lg_hex("u_rec=", (unsigned int)d_rec);
	if (!drv->funcs->IoDevctl) return -2;
	d_orig = drv->funcs->IoDevctl;
	drv->funcs->IoDevctl = cn_umd_devctl;
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	{
		int tfd = sceIoOpen("ms0:/P2CN/movie/F0141.pmf", 1, 0);
		lg_hex("u_tfd=", (unsigned int)tfd);
		if (tfd >= 0) sceIoClose(tfd);
	}
	lg_hex("u_sub=", (unsigned int)d_sub);
	lg_hex("u_match=", (unsigned int)&d_match_n);
	lg_s("u_hooked");
	return 0;
}

static int on_module_start(SceModule2 *mod)
{
	if (mod && k_streq(mod->modname, "sceMpeg_library")) {
		mpl_seen = 1;
	}
	if (mod && k_streq(mod->modname, "pspsys") && !installed) {
		unsigned int base = mod->text_addr;
		if (!base && mod->entry_addr) base = mod->entry_addr - 0x108u;
		lg_s("pspsys handler");
		lg_hex("text=", base);
		lg_hex("fmt=", (unsigned int)patch_path(mod));
		if (base) {
			lg_hex("uhook=", (unsigned int)hook_umd_driver());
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
	lg_s("=== P2CN patch v239 (user-mode trampolines into user buffer) ===");
	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_s("handler set");
	return 0;
}
int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	return 0;
}
