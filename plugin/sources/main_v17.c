/*
 * P2CN Patch v17 - UMD driver level redirection (approach proven by
 * Thesola10/umd-livepatch).
 *
 * Instead of hooking sceIoOpen (which user-mode code never reached on this
 * CFW), we take over the UMD driver's function table:
 *
 *     umd_drv = sctrlHENFindDriver("umd");
 *     orig    = *umd_drv->funcs;
 *     umd_drv->funcs->IoOpen   = h_IoOpen;    // remember the CPK file arg
 *     umd_drv->funcs->IoClose  = h_IoClose;
 *     umd_drv->funcs->IoDevctl = h_IoDevctl;  // raw sector reads
 *
 * When the game opens P2PT_ALL.cpk, we remember that file argument.  Every raw
 * sector read issued for that file is then served from ms0:/P2CN/P2PT_ALL.cpk
 * (offset = disc offset - 0x21EE0000), which also allows serving the tail of
 * the larger translated CPK even though it lies beyond the retail file's extent.
 * All other reads pass straight through to the original driver.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 17);
PSP_MAIN_THREAD_ATTR(0);

extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);
extern PspIoDrv *sctrlHENFindDriver(const char *drv);

#define LOGFILE "ms0:/P2CN/p2cn.log"
#define CN_CPK  "ms0:/P2CN/P2PT_ALL.cpk"

#define ISO_SECTOR     2048u
#define CPK_BASE_OFF   0x21EE0000u    /* LBA 0x43DC0 on the retail disc */
#define CPK_UMD_SIZE   0x0EE454B0u
#define CN_CPK_SIZE    0x0F1E0BB0u    /* 253,613,232 */

/* UMD raw-read devctl commands (from umd-livepatch) */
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
static PspIoDrvFileArg *cpk_arg;
static int cn_fd = -1;
static int redirects;
static int shown;
static int max_rel;
static int open_seen;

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

/* ---------- CPK backend ---------- */

static int cpk_read(unsigned int rel, void *buf, int len)
{
	int n;
	if (cn_fd < 0) {
		cn_fd = sceIoOpen(CN_CPK, PSP_O_RDONLY, 0777);
		if (cn_fd < 0) {
			lg_hex("cn cpk open failed ", (unsigned int)cn_fd);
			return -1;
		}
	}
	if (rel >= CN_CPK_SIZE) return -1;
	if (rel + len > CN_CPK_SIZE) len = CN_CPK_SIZE - rel;
	if (sceIoLseek(cn_fd, (SceOff)rel, PSP_SEEK_SET) < 0) return -1;
	n = sceIoRead(cn_fd, buf, len);
	return n;
}

/* ---------- driver hooks ---------- */

static int h_IoOpen(PspIoDrvFileArg *arg, char *file, int flags, SceMode mode)
{
	int ret = orig_funcs.IoOpen(arg, file, flags, mode);
	if (ret >= 0 && file && k_contains(file, "P2PT_ALL")) {
		cpk_arg = arg;
		open_seen = 1;
		lg_s("CPK opened via UMD driver");
	}
	return ret;
}

static int h_IoClose(PspIoDrvFileArg *arg)
{
	if (arg == cpk_arg) cpk_arg = 0;
	return orig_funcs.IoClose(arg);
}

static int h_IoDevctl(PspIoDrvFileArg *arg, const char *devname, unsigned int cmd,
		      void *indata, int inlen, void *outdata, int outlen)
{
	if (arg == cpk_arg && indata && outlen > 0 &&
	    (cmd == DEVCTL_READ_SECTORS || cmd == DEVCTL_READ_GENERAL || cmd == DEVCTL_READ_CACHE)) {
		unsigned int off = lba_to_off((lp_UmdLba *)indata);
		if (off >= CPK_BASE_OFF) {
			unsigned int rel = off - CPK_BASE_OFF;
			int n = cpk_read(rel, outdata, outlen);
			if (n > 0) {
				redirects++;
				if (rel > (unsigned int)max_rel) max_rel = (int)rel;
				if (shown < 12) {
					shown++;
					lg_hex("REDIR rel=0x", rel);
					lg_hex("      len=0x", (unsigned int)outlen);
				}
				return n;
			}
			if (shown < 16) {
				shown++;
				lg_hex("REDIR-FAIL rel=0x", rel);
			}
		}
	}
	return orig_funcs.IoDevctl(arg, devname, cmd, indata, inlen, outdata, outlen);
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;

	lg_s("=== P2CN patch v17 (umd driver) ===");

	umd_drv = sctrlHENFindDriver("umd");
	lg_hex("umd_drv = ", (unsigned int)umd_drv);
	if (!umd_drv || !umd_drv->funcs) {
		lg_s("no umd driver, abort");
		return 1;
	}

	orig_funcs = *umd_drv->funcs;
	lg_hex("orig IoDevctl = ", (unsigned int)orig_funcs.IoDevctl);

	umd_drv->funcs->IoOpen = h_IoOpen;
	umd_drv->funcs->IoClose = h_IoClose;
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
	lg_hex("STOP redirects=", (unsigned int)redirects);
	lg_hex("STOP max_rel=0x", (unsigned int)max_rel);
	lg_hex("STOP cpk_opened=", (unsigned int)open_seen);
	if (cn_fd >= 0) sceIoClose(cn_fd);
	return 0;
}
