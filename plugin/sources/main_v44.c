/*
 * P2CN Patch v44 - CFW detector.
 *
 * The PSP's "System Information" showed 6.60 PRO-B10 even after running
 * ARK Loader, but that string may simply not be rewritten by ARK.  This build
 * does nothing except ask the running CFW which functions it exports:
 *
 *   0x72F47790  sctrlHookImportByNID       (ARK-4 specific)
 *   0x56CEAF00  sctrlKernelQuerySystemCall (ARK-4 specific)
 *   0x1C90BECB  sctrlHENSetStartModuleHandler (both PRO and ARK)
 *   0xF988C1DC  sctrlHENPatchSyscall       (both)
 *
 * and lists any module whose name contains ARK or Infinity.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 44);
PSP_MAIN_THREAD_ATTR(0);

typedef struct SceModule2_s {
	struct SceModule2_s *next;
	unsigned short attribute;
	unsigned char version[2];
	char modname[27];
	char terminal;
	char mod_state;
	char unk1;
	char unk2[2];
	unsigned int unk3;
	int modid;
	unsigned int unk4;
	int mem_id;
	unsigned int mpid_text;
	unsigned int mpid_data;
	void *ent_top;
	unsigned int ent_size;
	void *stub_top;
	unsigned int stub_size;
	unsigned int entry_addr_;
	unsigned int unk5[4];
	unsigned int entry_addr;
	unsigned int gp_value;
	unsigned int text_addr;
	unsigned int text_size;
	unsigned int data_size;
	unsigned int bss_size;
	unsigned int nsegment;
	unsigned int segmentaddr[4];
	unsigned int segmentsize[4];
} SceModule2;

extern unsigned int sctrlHENFindFunction(char *szMod, char *szLib, unsigned int nid);
extern int sceKernelGetModuleIdList(SceUID *readbuf, int readbufsize, int *idcount);

#define LOGFILE "ms0:/P2CN/p2cn.log"

static int logn;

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
static void lg_text(const char *k, const char *v, int maxlen)
{
	char b[64];
	int i, n = 0;
	while (k && k[n]) n++;
	raw_write(k, n);
	for (i = 0; i < maxlen - 1 && v && v[i]; i++) { char c = v[i]; b[i] = (c >= 32 && c < 127) ? c : '.'; }
	b[i] = 0;
	lg_s(b);
}
static int k_find(const char *hay, const char *needle)
{
	int i, j;
	for (i = 0; hay && hay[i]; i++) {
		for (j = 0; needle[j]; j++) {
			char a = hay[i + j], b = needle[j];
			if (!a) return 0;
			if (a >= 'A' && a <= 'Z') a = (char)(a - 'A' + 'a');
			if (b >= 'A' && b <= 'Z') b = (char)(b - 'A' + 'a');
			if (a != b) break;
		}
		if (!needle[j]) return 1;
	}
	return 0;
}

int module_start(SceSize args, void *argp)
{
	static const char *libs[] = { "systemctrl", "SystemCtrlForKernel", "sceSystemCtrl", 0 };
	int i;

	(void)args; (void)argp;

	lg_s("=== P2CN patch v44 (CFW detector) ===");

	for (i = 0; libs[i]; i++) {
		lg_text("LIB ", libs[i], 32);
		lg_hex("  72F47790(HookImport)=", sctrlHENFindFunction((char *)libs[i], "SystemCtrlForKernel", 0x72F47790u));
		lg_hex("  56CEAF00(QuerySyscall)=", sctrlHENFindFunction((char *)libs[i], "SystemCtrlForKernel", 0x56CEAF00u));
		lg_hex("  1C90BECB(StartModHandler)=", sctrlHENFindFunction((char *)libs[i], "SystemCtrlForKernel", 0x1C90BECBu));
		lg_hex("  F988C1DC(PatchSyscall)=", sctrlHENFindFunction((char *)libs[i], "SystemCtrlForKernel", 0xF988C1DCu));
	}

	{
		SceUID ids[128];
		int count = 0, j;
		if (sceKernelGetModuleIdList(ids, (int)sizeof(ids), &count) >= 0) {
			lg_hex("modules=", (unsigned int)count);
			for (j = 0; j < count && j < 128; j++) {
				SceModule2 *m = (SceModule2 *)sceKernelFindModuleByUID(ids[j]);
				if (!m) continue;
				if (k_find(m->modname, "ARK") || k_find(m->modname, "Infinity") || k_find(m->modname, "systemctrl"))
					lg_text("MOD ", m->modname, 32);
			}
		}
	}

	lg_s("done");
	return 0;
}

int module_stop(SceSize args, void *argp) { (void)args; (void)argp; return 0; }
