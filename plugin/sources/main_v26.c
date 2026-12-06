/*
 * P2CN Patch v26 - isofs layer, pre-opened fd, direct I/O, silent callbacks.
 *
 * v24: isofs layer gives us real paths and the CN file opens, but logging
 * through IoFileMgr from inside the IoOpen callback corrupted the outer call
 * (1601 retries).
 * v25: creating a worker thread crashed.
 *
 * v26: pre-open the CN CPK in module_start, hook isofs IoOpen/IoRead/IoLseek,
 * and in IoRead call sceIoLseek/sceIoRead directly.  No log writes and no
 * thread creation happen inside any driver callback - diagnostics are only
 * written from module_stop.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 26);
PSP_MAIN_THREAD_ATTR(0);

extern PspIoDrv *sctrlHENFindDriver(const char *drv);

#define LOGFILE "ms0:/P2CN/p2cn.log"
#define CN_CPK  "ms0:/P2CN/P2PT_ALL.cpk"
#define CN_CPK_SIZE 0x0F1E0BB0u

static PspIoDrv *fs_drv;
static PspIoDrvFuncs fs_orig;
static PspIoDrvFileArg *cpk_arg;
static SceOff cpk_pos;
static int cnfd = -1;

static int redirects, fails, open_seen;
static int dbg_seek, dbg_read;
static unsigned char stage[16384] __attribute__((aligned(64)));

/* ---------- logging (module_start / module_stop only) ---------- */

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
static void *mem_copy(void *dst, const void *src, unsigned int n)
{
	unsigned char *d = dst;
	const unsigned char *s = src;
	while (n--) *d++ = *s++;
	return dst;
}

/* ---------- isofs hooks ---------- */

static int h_IoOpen(PspIoDrvFileArg *arg, char *file, int flags, SceMode mode)
{
	int r = fs_orig.IoOpen(arg, file, flags, mode);
	if (r >= 0 && file && k_contains(file, "P2PT_ALL")) {
		cpk_arg = arg;
		cpk_pos = 0;
		open_seen = 1;
	}
	return r;
}

static SceOff h_IoLseek(PspIoDrvFileArg *arg, SceOff ofs, int whence)
{
	if (arg && arg == cpk_arg) {
		if (whence == PSP_SEEK_SET) cpk_pos = ofs;
		else if (whence == PSP_SEEK_CUR) cpk_pos += ofs;
		else if (whence == PSP_SEEK_END) cpk_pos = (SceOff)CN_CPK_SIZE + ofs;
		return cpk_pos;
	}
	return fs_orig.IoLseek(arg, ofs, whence);
}

static int h_IoRead(PspIoDrvFileArg *arg, char *data, int len)
{
	if (arg && arg == cpk_arg) {
		if (cnfd >= 0 && cpk_pos >= 0 && (unsigned int)cpk_pos < CN_CPK_SIZE && len > 0) {
			int want = len;
			if (want > (int)sizeof(stage)) want = (int)sizeof(stage);
			if ((unsigned int)cpk_pos + (unsigned int)want > CN_CPK_SIZE)
				want = (int)(CN_CPK_SIZE - (unsigned int)cpk_pos);
			dbg_seek = (int)sceIoLseek(cnfd, cpk_pos, PSP_SEEK_SET);
			if (dbg_seek >= 0) {
				dbg_read = sceIoRead(cnfd, stage, want);
				if (dbg_read > 0) {
					mem_copy(data, stage, (unsigned int)dbg_read);
					cpk_pos += dbg_read;
					redirects++;
					return dbg_read;
				}
			}
			fails++;
		}
		return 0;
	}
	return fs_orig.IoRead(arg, data, len);
}

static int h_IoClose(PspIoDrvFileArg *arg)
{
	if (arg && arg == cpk_arg) cpk_arg = 0;
	return fs_orig.IoClose(arg);
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	const char *names[2] = { "isofs", "iso9660" };
	int i;

	(void)args; (void)argp;

	lg_s("=== P2CN patch v26 ===");

	cnfd = sceIoOpen(CN_CPK, PSP_O_RDONLY, 0777);
	lg_hex("cnfd=", (unsigned int)cnfd);
	if (cnfd < 0) return 1;

	fs_drv = 0;
	for (i = 0; i < 2 && !fs_drv; i++) fs_drv = sctrlHENFindDriver(names[i]);
	lg_hex("fs_drv=", (unsigned int)fs_drv);
	if (!fs_drv || !fs_drv->funcs) return 1;

	fs_orig = *fs_drv->funcs;
	fs_drv->funcs->IoOpen = h_IoOpen;
	fs_drv->funcs->IoRead = h_IoRead;
	fs_drv->funcs->IoLseek = h_IoLseek;
	fs_drv->funcs->IoClose = h_IoClose;
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_s("isofs patched");

	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	if (fs_drv && fs_drv->funcs) *fs_drv->funcs = fs_orig;
	lg_hex("STOP opened=", (unsigned int)open_seen);
	lg_hex("STOP redirects=", (unsigned int)redirects);
	lg_hex("STOP fails=", (unsigned int)fails);
	lg_hex("STOP dbg_seek=", (unsigned int)dbg_seek);
	lg_hex("STOP dbg_read=", (unsigned int)dbg_read);
	if (cnfd >= 0) sceIoClose(cnfd);
	return 0;
}
