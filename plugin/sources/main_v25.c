/*
 * P2CN Patch v25 - isofs hook with a worker thread doing all ms0 I/O.
 *
 * v24 proved the isofs layer is the right place: IoOpen gives us real paths
 * (/PSP_GAME/USRDIR/pack/P2PT_ALL.cpk) and the CN file opens fine.  But the
 * callback also wrote its log through IoFileMgr, which clobbered the IoFileMgr
 * IO context of the outer open: the game then retried the open 1601 times and
 * died.
 *
 * v25 therefore never touches IoFileMgr from inside a driver callback:
 *   - module_start opens the CN CPK and starts a worker thread
 *   - the callback only posts (offset, length) and waits on a semaphore
 *   - the worker performs lseek/read and copies into a shared buffer
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 25);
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

static SceUID sem_req = -1, sem_done = -1, worker_id = -1;
static volatile int req_off, req_len, req_done, req_result;
static unsigned char io_buf[16384] __attribute__((aligned(64)));

static int redirects, fails;

/* ---------- logging, only ever called outside driver callbacks ---------- */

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

/* ---------- worker thread: the only place that touches ms0 ---------- */

static int worker(SceSize args, void *argp)
{
	SceUInt timeout;
	int first = 1;
	(void)args; (void)argp;

	for (;;) {
		timeout = 1000000;
		if (sceKernelWaitSema(sem_req, 1, &timeout) < 0) continue;
		{
			int off = req_off;
			int len = req_len;
			int n = -1;
			if (cnfd >= 0 && off >= 0 && len > 0) {
				if (sceIoLseek(cnfd, (SceOff)off, PSP_SEEK_SET) >= 0)
					n = sceIoRead(cnfd, io_buf, len);
			}
			req_result = n;
			req_done = 1;
			sceKernelSignalSema(sem_done, 1);
			if (first) {
				first = 0;
				lg_hex("worker first off=", (unsigned int)off);
				lg_hex("  len=", (unsigned int)len);
				lg_hex("  ret=", (unsigned int)n);
			}
		}
	}
	return 0;
}

/* ---------- isofs hooks (no IoFileMgr calls here!) ---------- */

static int h_IoOpen(PspIoDrvFileArg *arg, char *file, int flags, SceMode mode)
{
	int r = fs_orig.IoOpen(arg, file, flags, mode);
	if (r >= 0 && file && k_contains(file, "P2PT_ALL")) {
		cpk_arg = arg;
		cpk_pos = 0;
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
		int n = 0;
		if (cpk_pos >= 0 && (unsigned int)cpk_pos < CN_CPK_SIZE && len > 0) {
			int want = len;
			if (want > (int)sizeof(io_buf)) want = (int)sizeof(io_buf);
			if ((unsigned int)cpk_pos + (unsigned int)want > CN_CPK_SIZE)
				want = (int)(CN_CPK_SIZE - (unsigned int)cpk_pos);
			req_off = (int)cpk_pos;
			req_len = want;
			req_done = 0;
			req_result = -1;
			if (sceKernelSignalSema(sem_req, 1) >= 0) {
				SceUInt t = 2000000;
				if (sceKernelWaitSema(sem_done, 1, &t) >= 0 && req_result > 0) {
					n = req_result;
					mem_copy(data, io_buf, (unsigned int)n);
					cpk_pos += n;
					redirects++;
					return n;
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

	lg_s("=== P2CN patch v25 (isofs + worker) ===");

	cnfd = sceIoOpen(CN_CPK, PSP_O_RDONLY, 0777);
	lg_hex("cnfd=", (unsigned int)cnfd);
	if (cnfd < 0) return 1;

	sem_req = sceKernelCreateSema("p2cn_req", 0, 0, 1, 0);
	sem_done = sceKernelCreateSema("p2cn_done", 0, 0, 1, 0);
	lg_hex("sem_req=", (unsigned int)sem_req);
	lg_hex("sem_done=", (unsigned int)sem_done);
	if (sem_req < 0 || sem_done < 0) return 1;

	worker_id = sceKernelCreateThread("p2cn_io", worker, 0x18, 0x2000, 0, 0);
	lg_hex("worker=", (unsigned int)worker_id);
	if (worker_id < 0) return 1;
	sceKernelStartThread(worker_id, 0, 0);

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
	lg_s("fs driver patched");

	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	if (fs_drv && fs_drv->funcs) *fs_drv->funcs = fs_orig;
	lg_hex("STOP redirects=", (unsigned int)redirects);
	lg_hex("STOP fails=", (unsigned int)fails);
	if (cnfd >= 0) sceIoClose(cnfd);
	return 0;
}
