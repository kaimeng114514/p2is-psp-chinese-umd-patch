/*
 * P2CN Patch v9 - safe probe + open logger
 *
 * v8 crashed: hooking every candidate blindly is unsafe because some MIPS
 * functions start with a branch/jump, which cannot be copied into a trampoline.
 * v9 checks the first four instructions first and only hooks safe prologues.
 *
 * Purpose of this build:
 *   - does the ctrl probe fire  -> inline hooks catch user-mode syscalls
 *   - log every sceIoOpen path (not just disc0:) -> see what the game opens
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <pspctrl.h>
#include <pspthreadman.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 9);
PSP_MAIN_THREAD_ATTR(0);

#define NID_sceIoOpen   0x109F50BC
#define NID_sceCtrlPeek 0x3A622550

extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);
extern void sceKernelDcacheWritebackAll(void);
extern void sceKernelIcacheInvalidateAll(void);

typedef int (*io_open_t)(const char *file, int flags, SceMode mode);
typedef int (*ctrl_t)(SceCtrlData *pad, int count);

#define LOGFILE "ms0:/P2CN/p2cn.log"

static int log_fd = -1;
static int log_budget = 12000;
static int open_calls, ctrl_calls, logged_opens;

static io_open_t real_open;
static ctrl_t real_ctrl_peek;

static unsigned int tramp_open[8] __attribute__((aligned(16)));
static unsigned int tramp_peek[8] __attribute__((aligned(16)));

/* ---------- helpers ---------- */

static int k_len(const char *s)
{
	int n = 0;
	while (s && s[n]) n++;
	return n;
}

static void lg(const char *s, int len)
{
	if (log_fd < 0 || len <= 0 || log_budget <= 0) return;
	if (len > log_budget) len = log_budget;
	log_budget -= len;
	sceIoWrite(log_fd, s, len);
}

static void lg_s(const char *s) { lg(s, k_len(s)); lg("\r\n", 2); }

static void lg_hex(const char *k, unsigned int v)
{
	static const char dig[] = "0123456789ABCDEF";
	char buf[16];
	int i;
	lg(k, k_len(k));
	for (i = 0; i < 8; i++) buf[i] = dig[(v >> ((7 - i) * 4)) & 0xF];
	buf[8] = 0;
	lg_s(buf);
}

static void lg_text(const char *k, const char *v, int maxlen)
{
	char buf[96];
	int i;
	lg(k, k_len(k));
	for (i = 0; i < maxlen - 1 && v[i]; i++) {
		char c = v[i];
		buf[i] = (c >= 32 && c < 127) ? c : '.';
	}
	buf[i] = 0;
	lg_s(buf);
}

/* ---------- safe inline hook ---------- */

static int safe_prologue(unsigned int *t)
{
	int i;
	for (i = 0; i < 4; i++) {
		unsigned int w = t[i];
		unsigned int op = w >> 26;
		unsigned int fn = w & 0x3F;
		if (op == 0x02 || op == 0x03 || op == 0x04 || op == 0x05 ||
		    op == 0x06 || op == 0x07 || op == 0x01) return 0;  /* j/jal/b* */
		if (op == 0 && (fn == 0x08 || fn == 0x09)) return 0;   /* jr/jalr */
	}
	return 1;
}

static void emit_jump(unsigned int *p, unsigned int dest)
{
	p[0] = 0x3C190000u | ((dest >> 16) & 0xFFFFu);
	p[1] = 0x37390000u | (dest & 0xFFFFu);
	p[2] = 0x03200008u;
	p[3] = 0x00000000u;
}

static int install_inline(unsigned int target, void *hook, unsigned int *tramp, const char *tag)
{
	unsigned int *t = (unsigned int *)target;
	int i;
	if (!target) { lg_text("SKIP ", tag, 40); return 0; }
	if (!safe_prologue(t)) {
		lg_text("UNSAFE ", tag, 40);
		lg_hex("  [0]=", t[0]);
		return 0;
	}
	for (i = 0; i < 4; i++) tramp[i] = t[i];
	emit_jump(tramp + 4, target + 16);
	emit_jump(t, (unsigned int)hook);
	sceKernelDcacheWritebackAll();
	sceKernelIcacheInvalidateAll();
	lg_text("HOOKED ", tag, 40);
	return 1;
}

/* ---------- hooks ---------- */

static int hook_open(const char *file, int flags, SceMode mode)
{
	open_calls++;
	if (logged_opens < 40) {
		logged_opens++;
		lg_text("OPEN ", file, 72);
	}
	return real_open(file, flags, mode);
}

static int hook_ctrl_peek(SceCtrlData *pad, int count)
{
	ctrl_calls++;
	return real_ctrl_peek(pad, count);
}

/* ---------- ticker ---------- */

static int ticker(SceSize args, void *argp)
{
	int i;
	(void)args; (void)argp;
	for (i = 0; i < 8; i++) {
		sceKernelDelayThread(3 * 1000 * 1000);
		lg_hex("tick opens=", (unsigned int)open_calls);
		lg_hex("  ctrl=", (unsigned int)ctrl_calls);
	}
	return 0;
}

/* ---------- module entry ---------- */

int module_start(SceSize args, void *argp)
{
	SceUID thid;
	(void)args; (void)argp;

	log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_TRUNC, 0777);
	if (log_fd < 0)
		log_fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
	lg_s("=== P2CN patch v9 boot ===");

	real_open = (io_open_t)sctrlHENFindFunction("sceIOFileManager", "IoFileMgrForKernel", NID_sceIoOpen);
	real_ctrl_peek = (ctrl_t)sctrlHENFindFunction("sceController_Service", "sceCtrl_driver", NID_sceCtrlPeek);
	lg_hex("open=", (unsigned int)real_open);
	lg_hex("peek=", (unsigned int)real_ctrl_peek);

	install_inline((unsigned int)real_open, (void *)hook_open, tramp_open, "sceIoOpen");
	install_inline((unsigned int)real_ctrl_peek, (void *)hook_ctrl_peek, tramp_peek, "sceCtrlPeek");

	thid = sceKernelCreateThread("p2cn_tick", ticker, 0x20, 0x2000, 0, 0);
	if (thid >= 0) sceKernelStartThread(thid, 0, 0);
	lg_hex("ticker=", (unsigned int)thid);

	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_hex("STOP opens=", (unsigned int)open_calls);
	lg_hex("STOP ctrl=", (unsigned int)ctrl_calls);
	sceIoClose(log_fd);
	return 0;
}
