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

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 280);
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
	int fd = sceIoOpen("host0:/p2cn.log", PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	if (fd < 0)
		fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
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


/* ---- prefetch thread: 512KB head copy + 512KB valid-range ring (v298) ---- */
#define RING_SIZE 0x140000u
#define HEAD_SIZE 0x20000u
#define RING_CHUNK 0x20000u

static unsigned char *ring_buf;
static unsigned char *head_buf;
static volatile int ring_ok, head_ok, ring_started;
static volatile int ring_rewind;
static volatile unsigned int ring_valid_start, ring_valid_end;
static volatile unsigned int ring_served;
static volatile unsigned int ring_size_file;
static volatile unsigned int c_hit_head, c_hit_ring, c_hit_nest, c_rewinds;
extern unsigned int sceKernelGetSystemTimeLow(void);
static volatile unsigned int c_tlast;

static int ring_thread_impl(SceSize args, void *argp)
{
	char path[40];
	const char *pre = "ms0:/P2CN/movie/";
	int i, k = 0, j, fd, n;
	unsigned int pos = 0;
	(void)args; (void)argp;
	for (i = 0; i < CN_MOVIE_LBA_N; i++) {
		const char *nm = cn_lba_name[i];
		if (nm[0] == 'F' && nm[1] == '0' && nm[2] == '1' && nm[3] == '4' && nm[4] == '1') break;
	}
	if (i >= CN_MOVIE_LBA_N) return 0;
	{
		const char *nm = cn_lba_name[i];
		for (j = 0; pre[j]; j++) path[k++] = pre[j];
		for (j = 0; nm[j] && k < 38; j++) path[k++] = nm[j];
		path[k] = 0;
	}
	fd = sceIoOpen(path, 1, 0);
	if (fd < 0) { lg_hex("rg_open=", (unsigned int)fd); return 0; }
	ring_size_file = cn_lba_size[i];
	{
		int hgot = sceIoRead(fd, head_buf, HEAD_SIZE);
		if (hgot == (int)HEAD_SIZE) head_ok = 1;
		lg_hex("rg_head=", (unsigned int)hgot);
		sceIoLseek(fd, (SceOff)0, 0);
	}
	while (1) {
		unsigned int lim, chunk, off;
		if (ring_rewind) {
			ring_rewind = 0;
			pos = 0;
			ring_valid_start = 0;
			ring_valid_end = 0;
			sceIoLseek(fd, (SceOff)0, 0);
		}
		lim = ring_served + RING_SIZE - RING_CHUNK;
		if (pos >= ring_size_file || pos >= lim) {
			sceKernelDelayThread(3000);
			continue;
		}
		chunk = ring_size_file - pos;
		if (chunk > RING_CHUNK) chunk = RING_CHUNK;
		if (pos + chunk > lim) chunk = lim - pos;
		off = pos % RING_SIZE;
		if (off + chunk > RING_SIZE) chunk = RING_SIZE - off;
		if ((int)chunk <= 0) { sceKernelDelayThread(3000); continue; }
		sceIoLseek(fd, (SceOff)pos, 0);
		n = sceIoRead(fd, ring_buf + off, (int)chunk);
		if (n <= 0) { lg_hex("rg_err=", (unsigned int)n); break; }
		pos += (unsigned int)n;
		ring_valid_end = pos;
		ring_valid_start = (pos > RING_SIZE) ? (pos - RING_SIZE) : 0;
		sceKernelDelayThread(500);
		if (sceKernelGetSystemTimeLow() - c_tlast > 400000u) {
			c_tlast = sceKernelGetSystemTimeLow();
			lg_hex("st_head=", c_hit_head);
			lg_hex("st_ring=", c_hit_ring);
			lg_hex("st_nest=", c_hit_nest);
			lg_hex("st_rw=", c_rewinds);
			lg_hex("st_vs=", ring_valid_start);
			lg_hex("st_ve=", ring_valid_end);
			lg_hex("st_sv=", ring_served);
			lg_hex("st_pos=", pos);
		}
	}
	sceIoClose(fd);
	return 0;
}

static void ring_start(void)
{
	SceUID uid, hu;
	unsigned int base;
	if (ring_started) return;
	ring_started = 1;
	hu = sceKernelAllocPartitionMemory(2, "p2head", 0, HEAD_SIZE + 0x100, 0);
	if (hu < 0) { lg_hex("rg_halloc=", (unsigned int)hu); return; }
	head_buf = (unsigned char *)sceKernelGetBlockHeadAddr(hu);
	uid = sceKernelAllocPartitionMemory(2, "p2ring", 0, RING_SIZE + 0x100, 0);
	if (uid < 0) { lg_hex("rg_alloc=", (unsigned int)uid); return; }
	base = (unsigned int)sceKernelGetBlockHeadAddr(uid);
	ring_buf = (unsigned char *)base;
	{
		int tr;
		SceUID th = -1;
		for (tr = 0; tr < 4; tr++) {
			th = sceKernelCreateThread("p2pref", ring_thread_impl, 0x20, 0x4000, 0, 0);
			lg_hex("rg_th=", (unsigned int)th);
			if (th >= 0) { sceKernelStartThread(th, 0, 0); break; }
			sceKernelDelayThread(20000);
		}
	}
	ring_ok = 1;
}

static int ring_available(unsigned int rel, unsigned int len)
{
	unsigned int end = rel + len;
	if (end < rel) return 0;
	if (end > ring_valid_end) return 0;
	return rel >= ring_valid_start;
}

static void ring_copy(unsigned char *dst, unsigned int rel, unsigned int len)
{
	unsigned int off = rel % RING_SIZE;
	unsigned int left = len;
	while (left) {
		unsigned int c = RING_SIZE - off;
		unsigned int q;
		if (c > left) c = left;
		for (q = 0; q < c; q++) dst[q] = ring_buf[off + q];
		dst += c;
		off = 0;
		left -= c;
	}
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
				if (rel == 0) { ring_rewind = 1; ring_served = 0; c_rewinds++; }
				if (head_ok && (unsigned long long)rel + want <= HEAD_SIZE) {
					unsigned int q;
					c_hit_head++;
					for (q = 0; q < want; q++) ((unsigned char *)outdata)[q] = head_buf[rel + q];
					if (rel + want > ring_served) ring_served = rel + want;
				} else if (ring_ok && ring_available(rel, want)) {
					c_hit_ring++;
					ring_copy((unsigned char *)outdata, rel, want);
					if (rel + want > ring_served) ring_served = rel + want;
				} else if (d_fd >= 0) {
					c_hit_nest++;
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);
					if (rel + want > ring_served) ring_served = rel + want;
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
	if (mod && k_streq(mod->modname, "pspsys") && !installed) {
		unsigned int base = mod->text_addr;
		if (!base && mod->entry_addr) base = mod->entry_addr - 0x108u;
		lg_s("pspsys handler");
		lg_hex("text=", base);
		lg_hex("fmt=", (unsigned int)patch_path(mod));
		if (base) {
			lg_hex("uhook=", (unsigned int)hook_umd_driver());
			ring_start();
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
	lg_s("=== P2CN patch v313 (1.25MB ring covers 1MB reads) ===");
	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_s("handler set");
	return 0;
}
int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	return 0;
}
