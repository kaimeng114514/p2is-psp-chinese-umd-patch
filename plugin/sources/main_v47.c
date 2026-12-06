/*
 * P2CN Patch v46 - dump the retail EBOOT from memory.
 *
 * The retail EBOOT on the UMD is encrypted and we own no decrypted copy; the
 * Chinese EBOOT was built from the PSN download version, so its code layout may
 * differ.  A kernel plugin can read the game's own memory after the loader has
 * decrypted and relocated it, so dump it to the memory stick and analyse it on
 * the PC.
 *
 * No hooks, no patching: this build only reads memory and writes a file.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 47);
PSP_MAIN_THREAD_ATTR(0);

extern unsigned int sctrlHENFindFunction(char *szMod, char *szLib, unsigned int nid);
extern int sceKernelGetModuleIdList(SceUID *readbuf, int readbufsize, int *idcount);

#define LOGFILE   "ms0:/P2CN/p2cn.log"
#define DUMPFILE  "ms0:/P2CN/memdump.bin"
#define DUMP_BASE 0x08800000u
#define DUMP_SIZE 0x01400000u   /* 20 MB of user RAM */

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);
typedef int (*io_read_t)(SceUID fd, void *data, int size);
typedef int (*io_write_t)(SceUID fd, const void *data, int size);
typedef int (*io_close_t)(SceUID fd);
typedef SceOff (*io_lseek_t)(SceUID fd, SceOff ofs, int whence);

static io_open_t  real_open;
static io_write_t real_write;
static io_close_t real_close;

static void lg_s(const char *s)
{
	int fd, n = 0;
	if (!real_open) return;
	while (s && s[n]) n++;
	fd = real_open(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	if (fd >= 0) { real_write(fd, s, n); real_write(fd, "\r\n", 2); real_close(fd); }
}
static void lg_hex(const char *k, unsigned int v)
{
	static const char d[] = "0123456789ABCDEF";
	char b[24];
	int i, n = 0;
	if (!real_open) return;
	while (k && k[n]) n++;
	for (i = 0; i < 8; i++) b[i] = d[(v >> ((7 - i) * 4)) & 0xF];
	b[8] = 0;
	{
		int fd = real_open(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
		if (fd >= 0) { real_write(fd, k, n); real_write(fd, b, 8); real_write(fd, "\r\n", 2); real_close(fd); }
	}
}

int module_start(SceSize args, void *argp)
{
	int fd, off;
	unsigned int written = 0;

	(void)args; (void)argp;

	real_open  = (io_open_t) sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", 0x109F50BCu);
	real_write = (io_write_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", 0x42EC03ACu);
	real_close = (io_close_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", 0x810C4BC3u);

	lg_s("=== P2CN patch v47 (memory dump 20MB) ===");
	lg_hex("real_open=", (unsigned int)real_open);
	if (!real_open || !real_write || !real_close) return 1;

	fd = real_open(DUMPFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_TRUNC, 0777);
	lg_hex("dump fd=", (unsigned int)fd);
	if (fd >= 0) {
		for (off = 0; off < (int)DUMP_SIZE; off += 0x10000) {
			int n = real_write(fd, (const void *)(DUMP_BASE + (unsigned int)off), 0x10000);
			if (n <= 0) break;
			written += (unsigned int)n;
		}
		real_close(fd);
	}
	lg_hex("dump bytes=", written);
	lg_s("done");
	return 0;
}

int module_stop(SceSize args, void *argp) { (void)args; (void)argp; return 0; }
