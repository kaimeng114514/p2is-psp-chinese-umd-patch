/*
 * P2CN Patch v24 - hook the ISO9660 filesystem driver (file level).
 *
 * v17 hooked sctrlHENFindDriver("umd") and its IoOpen never fired: that is the
 * block device layer, which only sees raw sector reads (devctl).  The layer
 * that actually resolves disc0:/ paths is the ISO9660 filesystem driver.
 *
 * v24 hooks that driver's IoOpen/IoRead/IoLseek/IoClose instead:
 *   - IoOpen tells us the real file name -> we recognise P2PT_ALL.cpk
 *   - IoRead is then served from ms0:/P2CN/P2PT_ALL.cpk, tracking our own
 *     position, so the translated CPK's larger size is not clipped by the
 *     retail file's extent.
 * Unlike v19-v23 this callback should not be inside the UMD block-device
 * lock, so re-entering IoFileMgr for ms0 may be safe.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 24);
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
static int redirects, fails, disabled;
static SceOff last_seek;
static int last_read;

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

/* ---------- filesystem driver hooks ---------- */

static int h_IoOpen(PspIoDrvFileArg *arg, char *file, int flags, SceMode mode)
{
	int r = fs_orig.IoOpen(arg, file, flags, mode);
	lg_hex("IoOpen ret=", (unsigned int)r);
	if (file) {
		char b[64];
		int i;
		for (i = 0; i < 62 && file[i]; i++) b[i] = (file[i] >= 32 && file[i] < 127) ? file[i] : '.';
		b[i] = 0;
		lg_s(b);
	}
	if (r >= 0 && file && k_contains(file, "P2PT_ALL")) {
		if (cnfd < 0) cnfd = sceIoOpen(CN_CPK, PSP_O_RDONLY, 0777);
		cpk_arg = arg;
		cpk_pos = 0;
		lg_hex("CPK tracked, cnfd=", (unsigned int)cnfd);
	}
	return r;
}

static SceOff h_IoLseek(PspIoDrvFileArg *arg, SceOff ofs, int whence)
{
	if (arg && arg == cpk_arg && !disabled) {
		if (whence == PSP_SEEK_SET) cpk_pos = ofs;
		else if (whence == PSP_SEEK_CUR) cpk_pos += ofs;
		else if (whence == PSP_SEEK_END) cpk_pos = (SceOff)CN_CPK_SIZE + ofs;
		return cpk_pos;
	}
	return fs_orig.IoLseek(arg, ofs, whence);
}

static int h_IoRead(PspIoDrvFileArg *arg, char *data, int len)
{
	if (arg && arg == cpk_arg && cnfd >= 0 && !disabled) {
		int n;
		if (cpk_pos < 0) cpk_pos = 0;
		if ((unsigned int)cpk_pos >= CN_CPK_SIZE) return 0;
		if ((unsigned int)cpk_pos + (unsigned int)len > CN_CPK_SIZE)
			len = (int)(CN_CPK_SIZE - (unsigned int)cpk_pos);
		last_seek = sceIoLseek(cnfd, cpk_pos, PSP_SEEK_SET);
		if (last_seek >= 0) {
			n = sceIoRead(cnfd, data, len);
			last_read = n;
			if (n > 0) {
				cpk_pos += n;
				redirects++;
				if (redirects == 1) lg_hex("first read len=", (unsigned int)n);
				return n;
			}
		}
		fails++;
		if (fails == 1) {
			lg_hex("read fail seek=", (unsigned int)last_seek);
			lg_hex("  read=", (unsigned int)last_read);
		}
		if (fails >= 8) {
			disabled = 1;
			lg_s("self-disabled");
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
	const char *names[3] = { "isofs", "iso9660", "umd" };
	int i;

	(void)args; (void)argp;

	lg_s("=== P2CN patch v24 (isofs hook) ===");

	fs_drv = 0;
	for (i = 0; i < 3 && !fs_drv; i++) {
		fs_drv = sctrlHENFindDriver(names[i]);
		if (fs_drv) {
			lg_s(names[i]);
			lg_hex("  drv=", (unsigned int)fs_drv);
		}
	}
	if (!fs_drv || !fs_drv->funcs) { lg_s("no fs driver"); return 1; }

	fs_orig = *fs_drv->funcs;
	lg_hex("orig IoOpen=", (unsigned int)fs_orig.IoOpen);
	lg_hex("orig IoRead=", (unsigned int)fs_orig.IoRead);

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
