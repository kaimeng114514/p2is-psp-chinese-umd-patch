/*
 * P2CN Patch v22 - talk to the Memory Stick driver directly.
 *
 * v19/v20/v21 proved that IoFileMgr cannot be re-entered from inside the UMD
 * driver callback (deadlock / error 0x80020324).  v22 therefore bypasses
 * IoFileMgr entirely: it fetches the "ms" driver with sctrlHENFindDriver(),
 * builds its own PspIoDrvFileArg, and calls the driver's IoOpen/IoLseek/IoRead
 * function pointers directly.  Driver-level calls do not take the IoFileMgr
 * global lock, so they may be safe inside the callback.
 *
 * Note: the driver sees the path *after* the device prefix, so we try both
 * "ms0:/P2CN/P2PT_ALL.cpk" and "/P2CN/P2PT_ALL.cpk" at startup and keep the
 * one that opens.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 23);
PSP_MAIN_THREAD_ATTR(0);

extern PspIoDrv *sctrlHENFindDriver(const char *drv);

#define LOGFILE "ms0:/P2CN/p2cn.log"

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

static PspIoDrv *umd_drv, *ms_drv;
static PspIoDrvFuncs umd_orig;
static PspIoDrvArg ms_arg;
static SceIoCwd ms_cwd;
static PspIoDrvFileArg ms_file;
static int ms_ready;
static int redirects, fails, disabled;
static int last_seek, last_read;

static unsigned char stage[16384] __attribute__((aligned(64)));

/* ---------- logging ---------- */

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

/* ---------- memory stick via driver functions ---------- */

static int ms_drv_open(const char *path)
{
	ms_arg.drv = ms_drv;
	ms_arg.arg = 0;
	ms_arg.user_fd_count = 0;

	ms_file.flags = 0;
	ms_file.fs_num = 0;
	ms_file.drv = &ms_arg;
	ms_file.dev_attr = 0;
	ms_file.arg = 0;
	ms_cwd.next = 0;
	ms_cwd.path_name = "/";
	ms_cwd.drv = &ms_arg;
	ms_cwd.cwd_private = 0;
	ms_cwd.ref_count = 1;
	ms_file.cwd = &ms_cwd;
	ms_file.file_pos = 0;

	return ms_drv->funcs->IoOpen(&ms_file, (char *)path, PSP_O_RDONLY, 0777);
}

static void *mem_copy(void *dst, const void *src, unsigned int n)
{
	unsigned char *d = dst;
	const unsigned char *s = src;
	while (n--) *d++ = *s++;
	return dst;
}

static unsigned int lba_to_off(lp_UmdLba *p)
{
	if (!p->byte_size_start) return (unsigned int)p->lba_top * ISO_SECTOR;
	if (p->byte_size_centre) return (unsigned int)p->lba_top * ISO_SECTOR - p->byte_size_start + ISO_SECTOR;
	if (!p->byte_size_last) return (unsigned int)p->lba_top * ISO_SECTOR + p->byte_size_start;
	return (unsigned int)p->lba_top * ISO_SECTOR - p->byte_size_start + ISO_SECTOR;
}

/* ---------- hook ---------- */

static int h_IoDevctl(PspIoDrvFileArg *arg, const char *devname, unsigned int cmd,
		      void *indata, int inlen, void *outdata, int outlen)
{
	if (!disabled && ms_ready && indata && outdata && outlen > 0 &&
	    (cmd == DEVCTL_READ_SECTORS || cmd == DEVCTL_READ_GENERAL || cmd == DEVCTL_READ_CACHE)) {
		lp_UmdLba *p = (lp_UmdLba *)indata;
		unsigned int off = lba_to_off(p);
		if (off >= CPK_BASE_OFF && off < CPK_END_OFF) {
			unsigned int rel = off - CPK_BASE_OFF;
			int want = outlen;
			int done = 0;
			if (want > (int)sizeof(stage)) want = (int)sizeof(stage);
			if (rel + (unsigned int)want > CN_CPK_SIZE) want = (int)(CN_CPK_SIZE - rel);
			last_seek = (int)ms_drv->funcs->IoLseek(&ms_file, (SceOff)rel, PSP_SEEK_SET);
			if (last_seek >= 0) {
				last_read = ms_drv->funcs->IoRead(&ms_file, (char *)stage, want);
				if (last_read > 0) {
					mem_copy(outdata, stage, (unsigned int)last_read);
					done = last_read;
				}
			}
			if (done > 0) {
				redirects++;
				if (redirects == 1) lg_hex("first redirect len=", (unsigned int)done);
				return done;
			}
			fails++;
			if (fails == 1) {
				lg_hex("fail1 rel=0x", rel);
				lg_hex("  seek=", (unsigned int)last_seek);
				lg_hex("  read=", (unsigned int)last_read);
			}
			if (fails >= 8) {
				disabled = 1;
				if (umd_drv && umd_drv->funcs) *umd_drv->funcs = umd_orig;
			}
		}
	}
	return umd_orig.IoDevctl(arg, devname, cmd, indata, inlen, outdata, outlen);
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	int r1, r2;

	(void)args; (void)argp;

	lg_s("=== P2CN patch v23 (fatms driver) ===");

	ms_drv = sctrlHENFindDriver("fatms");
	if (ms_drv)
		lg_s("found fatms driver");
	else {
		ms_drv = sctrlHENFindDriver("ms");
		if (ms_drv)
			lg_s("found ms driver (block device)");
	}
	lg_hex("ms_drv=", (unsigned int)ms_drv);
	if (!ms_drv || !ms_drv->funcs) { lg_s("no ms driver"); return 1; }

	/* try with and without the device prefix */
	r1 = ms_drv_open("ms0:/P2CN/P2PT_ALL.cpk");
	lg_hex("open(ms0:/...)= ", (unsigned int)r1);
	if (r1 >= 0) {
		ms_ready = 1;
	} else {
		r2 = ms_drv_open("/P2CN/P2PT_ALL.cpk");
		lg_hex("open(/...)= ", (unsigned int)r2);
		if (r2 >= 0) ms_ready = 1;
	}
	if (ms_ready) {
		int n = ms_drv->funcs->IoRead(&ms_file, (char *)stage, 16);
		lg_hex("probe read=", (unsigned int)n);
		lg_hex("probe byte0=", (unsigned int)stage[0]);
	}

	umd_drv = sctrlHENFindDriver("umd");
	lg_hex("umd_drv=", (unsigned int)umd_drv);
	if (!umd_drv || !umd_drv->funcs) return 1;
	umd_orig = *umd_drv->funcs;
	umd_drv->funcs->IoDevctl = h_IoDevctl;
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_s("driver patched");

	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	if (umd_drv && umd_drv->funcs) *umd_drv->funcs = umd_orig;
	lg_hex("STOP redirects=", (unsigned int)redirects);
	lg_hex("STOP fails=", (unsigned int)fails);
	return 0;
}
