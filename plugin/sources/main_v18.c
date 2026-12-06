/*
 * P2CN Patch v18 - pure LBA-range redirection + I/O diagnostics.
 *
 * v17 showed that the game never reaches the UMD driver's IoOpen: on PSP the
 * ISO9660 parsing for disc0: is done by the upper isofs layer, so the UMD
 * driver only ever sees raw sector reads (devctl).  Therefore we redirect by
 * absolute disc offset instead of by file name, exactly like umd-livepatch.
 *
 * CPK region on the retail disc: LBA 0x43DC0 .. 0x61A50
 *   -> byte offset 0x21EE0000 .. 0x21EE0000+0x0EE454B0
 * Reads inside that exclusive range are served from
 * ms0:/P2CN/P2PT_ALL.cpk at (offset - 0x21EE0000).
 * Every read devctl is logged (first 24) with its LBA / offset / length so we
 * can see how the game actually reads the disc.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 18);
PSP_MAIN_THREAD_ATTR(0);

extern PspIoDrv *sctrlHENFindDriver(const char *drv);

#define LOGFILE "ms0:/P2CN/p2cn.log"
#define CN_CPK  "ms0:/P2CN/P2PT_ALL.cpk"

#define ISO_SECTOR     2048u
#define CPK_BASE_OFF   0x21EE0000u
#define CPK_UMD_SIZE   0x0EE454B0u
#define CPK_END_OFF    (CPK_BASE_OFF + CPK_UMD_SIZE)
#define CN_CPK_SIZE    0x0F1E0BB0u

#define DEVCTL_READ_GENERAL 0x01E380C0u
#define DEVCTL_READ_SECTORS 0x01F200A1u
#define DEVCTL_READ_CACHE   0x01F200A2u

typedef struct {
	int unknown1;
	int cmd;
	int lba_top;
	int lba_size;
	int byte_size_total;
	int byte_size_centre;
	int byte_size_start;
	int byte_size_last;
} lp_UmdLba;

static PspIoDrv *umd_drv;
static PspIoDrvFuncs orig_funcs;
static int cn_fd = -1;
static int redirects, devctls, shown_reads, shown_opens;
static int tail_reads;
static unsigned int max_rel;

/* ---------- logging ---------- */

static void raw_write(const char *s, int len)
{
	int fd;
	if (len <= 0) return;
	fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	if (fd >= 0) {
		sceIoWrite(fd, s, len);
		sceIoClose(fd);
	}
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
static void lg_dec(const char *k, int v)
{
	char b[16];
	int i = 0, j;
	if (v < 0) { raw_write("-", 1); v = -v; }
	do { b[i++] = (char)('0' + v % 10); v /= 10; } while (v);
	raw_write(k, (int)sizeof(k) ? 0 : 0);
	{
		char out[16];
		int n = 0;
		while (k && k[n]) n++;
		raw_write(k, n);
	}
	for (j = i - 1; j >= 0; j--) raw_write(&b[j], 1);
	raw_write("\r\n", 2);
}

/* ---------- helpers ---------- */

static char lowc(char c) { return (c >= 'A' && c <= 'Z') ? (char)(c - 'A' + 'a') : c; }
static int k_contains(const char *hay, const char *needle)
{
	int i, j;
	if (!hay || !needle) return 0;
	for (i = 0; hay[i]; i++) {
		for (j = 0; needle[j]; j++) {
			if (!hay[i + j]) return 0;
			if (lowc(hay[i + j]) != lowc(needle[j])) break;
		}
		if (!needle[j]) return 1;
	}
	return 0;
}

static unsigned int lba_to_off(lp_UmdLba *p)
{
	unsigned int offset;
	if (!p->byte_size_start) {
		offset = (unsigned int)p->lba_top * ISO_SECTOR;
	} else if (p->byte_size_centre) {
		offset = (unsigned int)p->lba_top * ISO_SECTOR - p->byte_size_start + ISO_SECTOR;
	} else if (!p->byte_size_last) {
		offset = (unsigned int)p->lba_top * ISO_SECTOR + p->byte_size_start;
	} else {
		offset = (unsigned int)p->lba_top * ISO_SECTOR - p->byte_size_start + ISO_SECTOR;
	}
	return offset;
}

static int cpk_read(unsigned int rel, void *buf, int len)
{
	int n;
	if (cn_fd < 0) {
		cn_fd = sceIoOpen(CN_CPK, PSP_O_RDONLY, 0777);
		if (cn_fd < 0) { lg_hex("cn open failed ", (unsigned int)cn_fd); return -1; }
	}
	if (rel >= CN_CPK_SIZE) return -1;
	if (rel + (unsigned int)len > CN_CPK_SIZE) len = (int)(CN_CPK_SIZE - rel);
	if (sceIoLseek(cn_fd, (SceOff)rel, PSP_SEEK_SET) < 0) return -1;
	n = sceIoRead(cn_fd, buf, len);
	return n;
}

/* ---------- driver hooks ---------- */

static int h_IoOpen(PspIoDrvFileArg *arg, char *file, int flags, SceMode mode)
{
	int ret;
	if (shown_opens < 10) {
		shown_opens++;
		lg_s("IoOpen:");
		if (file) {
			char b[64];
			int i;
			for (i = 0; i < 62 && file[i]; i++) b[i] = (file[i] >= 32 && file[i] < 127) ? file[i] : '.';
			b[i] = 0;
			lg_s(b);
		}
	}
	ret = orig_funcs.IoOpen(arg, file, flags, mode);
	return ret;
}

static int h_IoDevctl(PspIoDrvFileArg *arg, const char *devname, unsigned int cmd,
		      void *indata, int inlen, void *outdata, int outlen)
{
	devctls++;
	if (indata && (cmd == DEVCTL_READ_SECTORS || cmd == DEVCTL_READ_GENERAL || cmd == DEVCTL_READ_CACHE)) {
		lp_UmdLba *p = (lp_UmdLba *)indata;
		unsigned int off = lba_to_off(p);
		if (shown_reads < 24) {
			shown_reads++;
			lg_hex("READ lba=0x", (unsigned int)p->lba_top);
			lg_hex("     off=0x", off);
			lg_dec("     len=", outlen);
		}
		if (off >= CPK_BASE_OFF && off < CPK_END_OFF) {
			unsigned int rel = off - CPK_BASE_OFF;
			int n = cpk_read(rel, outdata, outlen);
			if (n > 0) {
				redirects++;
				if (rel > max_rel) max_rel = rel;
				if (redirects <= 8) {
					lg_hex("REDIR rel=0x", rel);
					lg_dec("      len=", n);
				}
				return n;
			}
			lg_hex("REDIR-FAIL rel=0x", rel);
		} else if (off >= CPK_END_OFF && off < CPK_BASE_OFF + CN_CPK_SIZE) {
			tail_reads++;
			if (tail_reads <= 8) lg_hex("TAIL read off=0x", off);
		}
	}
	return orig_funcs.IoDevctl(arg, devname, cmd, indata, inlen, outdata, outlen);
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;

	lg_s("=== P2CN patch v18 (lba range) ===");

	umd_drv = sctrlHENFindDriver("umd");
	lg_hex("umd_drv=", (unsigned int)umd_drv);
	if (!umd_drv || !umd_drv->funcs) { lg_s("no umd driver"); return 1; }

	orig_funcs = *umd_drv->funcs;
	lg_hex("orig IoDevctl=", (unsigned int)orig_funcs.IoDevctl);

	umd_drv->funcs->IoOpen = h_IoOpen;
	umd_drv->funcs->IoDevctl = h_IoDevctl;
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_s("driver patched");

	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	if (umd_drv && umd_drv->funcs) *umd_drv->funcs = orig_funcs;
	lg_hex("STOP devctls=", (unsigned int)devctls);
	lg_hex("STOP redirects=", (unsigned int)redirects);
	lg_hex("STOP max_rel=0x", max_rel);
	lg_hex("STOP tail_reads=", (unsigned int)tail_reads);
	if (cn_fd >= 0) sceIoClose(cn_fd);
	return 0;
}
