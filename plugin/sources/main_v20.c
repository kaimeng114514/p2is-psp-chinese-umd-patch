/*
 * P2CN Patch v20 - open the CPK before hooking, only lseek/read inside the hook.
 *
 * v19 died on the very first attempt to open ms0:/P2CN/P2PT_ALL.cpk from inside
 * the UMD driver callback: re-entering IoFileMgr to open another device from a
 * driver callback deadlocks.  v20 therefore opens the file once in module_start
 * (before any UMD activity), keeps the fd, and only performs lseek/read inside
 * the callback.  If that still fails, the hook disables itself after 8 tries.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 20);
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
	int unknown1, cmd, lba_top, lba_size;
	int byte_size_total, byte_size_centre, byte_size_start, byte_size_last;
} lp_UmdLba;

static PspIoDrv *umd_drv;
static PspIoDrvFuncs orig_funcs;
static int cn_fd = -1;
static int redirects, fails, disabled;
static int last_seek, last_read;

/* ---------- logging (only used outside the callback, or on first events) ---------- */

static void raw_write(const char *s, int len)
{
	int fd;
	if (len <= 0) return;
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

static unsigned int lba_to_off(lp_UmdLba *p)
{
	if (!p->byte_size_start) return (unsigned int)p->lba_top * ISO_SECTOR;
	if (p->byte_size_centre) return (unsigned int)p->lba_top * ISO_SECTOR - p->byte_size_start + ISO_SECTOR;
	if (!p->byte_size_last) return (unsigned int)p->lba_top * ISO_SECTOR + p->byte_size_start;
	return (unsigned int)p->lba_top * ISO_SECTOR - p->byte_size_start + ISO_SECTOR;
}

static int h_IoDevctl(PspIoDrvFileArg *arg, const char *devname, unsigned int cmd,
		      void *indata, int inlen, void *outdata, int outlen)
{
	if (!disabled && cn_fd >= 0 && indata && outlen > 0 &&
	    (cmd == DEVCTL_READ_SECTORS || cmd == DEVCTL_READ_GENERAL || cmd == DEVCTL_READ_CACHE)) {
		lp_UmdLba *p = (lp_UmdLba *)indata;
		unsigned int off = lba_to_off(p);
		if (off >= CPK_BASE_OFF && off < CPK_END_OFF) {
			unsigned int rel = off - CPK_BASE_OFF;
			int len = outlen;
			int n = -1;
			if (rel < CN_CPK_SIZE) {
				if (rel + (unsigned int)len > CN_CPK_SIZE) len = (int)(CN_CPK_SIZE - rel);
				last_seek = (int)sceIoLseek(cn_fd, (SceOff)rel, PSP_SEEK_SET);
				if (last_seek >= 0) {
					n = sceIoRead(cn_fd, outdata, len);
					last_read = n;
				}
			}
			if (n > 0) {
				redirects++;
				return n;
			}
			fails++;
			if (fails == 1) {
				/* one diagnostic line only, written through the outer helper */
				lg_hex("first fail rel=0x", rel);
				lg_hex("  seek=", (unsigned int)last_seek);
				lg_hex("  read=", (unsigned int)last_read);
			}
			if (fails >= 8) {
				disabled = 1;
				if (umd_drv && umd_drv->funcs) *umd_drv->funcs = orig_funcs;
			}
		}
	}
	return orig_funcs.IoDevctl(arg, devname, cmd, indata, inlen, outdata, outlen);
}

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;

	lg_s("=== P2CN patch v20 ===");

	cn_fd = sceIoOpen(CN_CPK, PSP_O_RDONLY, 0777);
	lg_hex("cn_fd=", (unsigned int)cn_fd);
	if (cn_fd < 0) return 1;

	umd_drv = sctrlHENFindDriver("umd");
	lg_hex("umd_drv=", (unsigned int)umd_drv);
	if (!umd_drv || !umd_drv->funcs) return 1;
	orig_funcs = *umd_drv->funcs;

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
	lg_hex("STOP fails=", (unsigned int)fails);
	if (cn_fd >= 0) sceIoClose(cn_fd);
	return 0;
}
