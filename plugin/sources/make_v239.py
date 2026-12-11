# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v237.c', encoding='utf-8').read()
src = src.replace('1, 237', '1, 239').replace('v237 (probe sceMpeg_library functions)',
                                               'v239 (user-mode trampolines into user buffer)')

extra = r'''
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
'''
marker = 'static int cn_umd_devctl('
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
old = '''				if (mpl_seen && !mpl_probed) probe_mpl();'''
new = '''				if (mpl_seen && !mp_done2) install_mp3();
				mp_log_done();'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v239.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v239 ok')
