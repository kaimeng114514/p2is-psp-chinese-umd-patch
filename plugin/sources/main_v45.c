/*
 * P2CN Patch v45 - find which loaded module exports SystemCtrlForKernel NIDs.
 *
 * v44 showed sctrlHENFindFunction() needs the exact module name, and our
 * guesses were wrong (it returned 0 even for a NID that definitely exists).
 * So walk the export tables of every loaded module and report which one
 * exports SystemCtrlForKernel, and which of the ARK-only NIDs it contains.
 */

#include <pspkernel.h>
#include <pspiofilemgr.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 45);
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

typedef struct {
	const char *libname;
	unsigned char version[2];
	unsigned short attribute;
	unsigned char len;
	unsigned char vstubcount;
	unsigned short stubcount;
	unsigned int *entrytable;
} SceLibEntryTable;

extern int sceKernelGetModuleIdList(SceUID *readbuf, int readbufsize, int *idcount);

#define LOGFILE "ms0:/P2CN/p2cn.log"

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
static int k_streq(const char *a, const char *b)
{
	int i = 0;
	if (!a || !b) return 0;
	while (a[i] && b[i]) { if (a[i] != b[i]) return 0; i++; }
	return a[i] == 0 && b[i] == 0;
}

int module_start(SceSize args, void *argp)
{
	SceUID ids[128];
	int count = 0, i;

	(void)args; (void)argp;

	lg_s("=== P2CN patch v45 (export table scan) ===");

	if (sceKernelGetModuleIdList(ids, (int)sizeof(ids), &count) < 0) {
		lg_s("no module list");
		return 1;
	}
	lg_hex("modules=", (unsigned int)count);

	for (i = 0; i < count && i < 128; i++) {
		SceModule2 *m = (SceModule2 *)sceKernelFindModuleByUID(ids[i]);
		unsigned int off = 0;
		if (!m || !m->ent_top || !m->ent_size) continue;

		while (off + sizeof(SceLibEntryTable) <= m->ent_size) {
			SceLibEntryTable *e = (SceLibEntryTable *)((unsigned char *)m->ent_top + off);
			if (!e->len) break;
			if (e->libname && k_streq(e->libname, "SystemCtrlForKernel") && e->entrytable) {
				int total = e->vstubcount + e->stubcount;
				int j;
				lg_text("EXPORTER ", m->modname, 32);
				lg_hex("  entries=", (unsigned int)total);
				for (j = 0; j < total && j < 128; j++) {
					unsigned int nid = e->entrytable[j];
					if (nid == 0x72F47790u || nid == 0x56CEAF00u ||
					    nid == 0x1C90BECBu || nid == 0xF988C1DCu) {
						lg_hex("  nid=", nid);
						lg_hex("    fn=", e->entrytable[total + j]);
					}
				}
			}
			off += (unsigned int)e->len * 4u;
		}
	}

	lg_s("done");
	return 0;
}

int module_stop(SceSize args, void *argp) { (void)args; (void)argp; return 0; }
