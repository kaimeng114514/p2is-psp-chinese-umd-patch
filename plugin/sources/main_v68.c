/*
 * P2CN Patch v68 - patch the CPK path string inside pspsys at module start.
 *
 * The sceIoOpen import stub is finalized by the loader after the start-module
 * callback, so stub patches get overwritten. String patches do not: if the
 * game keeps the CPK path (or the disc prefix) as a constant, rewriting it in
 * place makes the very first CPK open go to ms0.
 */
#include <pspkernel.h>
#include <pspiofilemgr.h>

PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 68);
PSP_MAIN_THREAD_ATTR(0);

#define LOGFILE "ms0:/P2CN/p2cn.log"
#define NEWPATH "ms0:/P2CN/P2PT_ALL.cpk"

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

typedef int (*STMOD_HANDLER)(SceModule2 *);
extern STMOD_HANDLER sctrlHENSetStartModuleHandler(STMOD_HANDLER new_handler);

static STMOD_HANDLER prev_handler;
static int busy;

static void raw_write(const char *s, int len)
{
	int fd = sceIoOpen(LOGFILE, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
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
	char b[80];
	int i, n = 0;
	if (!v) return;
	while (k && k[n]) n++;
	raw_write(k, n);
	for (i = 0; i < maxlen - 1 && v[i]; i++) { char c = v[i]; b[i] = (c >= 32 && c < 127) ? c : '.'; }
	b[i] = 0;
	raw_write(b, i);
	raw_write("\r\n", 2);
}
static int k_streq(const char *a, const char *b)
{
	int i = 0;
	if (!a || !b) return 0;
	while (a[i] && b[i]) { if (a[i] != b[i]) return 0; i++; }
	return a[i] == 0 && b[i] == 0;
}
static int seg_has(unsigned char *s, unsigned int len, const char *pat, unsigned int plen)
{
	unsigned int i;
	for (i = 0; i + plen <= len; i++) {
		unsigned int j;
		for (j = 0; j < plen; j++) if (s[i + j] != (unsigned char)pat[j]) break;
		if (j == plen) return (int)i;
	}
	return -1;
}
static int patch_path_strings(SceModule2 *m)
{
	unsigned char *seg[2];
	unsigned int len[2];
	int k, hits = 0;
	seg[0] = (unsigned char *)m->segmentaddr[0];
	len[0] = m->segmentsize[0];
	seg[1] = (unsigned char *)m->segmentaddr[1];
	len[1] = m->segmentsize[1];
	for (k = 0; k < 2; k++) {
		unsigned int scan = 0;
		if (!seg[k] || !len[k]) continue;
		while (scan < len[k]) {
			int off = seg_has(seg[k] + scan, len[k] - scan, "P2PT_ALL", 8);
			unsigned int s, i;
			if (off < 0) break;
			s = scan + (unsigned int)off;
			while (s > 0 && seg[k][s - 1] != 0) s--;
			if (hits < 4) {
				lg_text("str ", (const char *)(seg[k] + s), 64);
				lg_hex("str_off=", (unsigned int)(seg[k] + s));
			}
			{
				const char *np = NEWPATH;
				unsigned int start = s;
				/* only rewrite when the string starts with disc0: or is relative */
				if (seg[k][start] != 0 &&
				    ((seg[k][start] == 'd' && seg[k][start+1] == 'i') ||
				     (seg[k][start] == 'P' && seg[k][start+1] == '2'))) {
					for (i = 0; np[i]; i++) seg[k][start + i] = (unsigned char)np[i];
					seg[k][start + i] = 0;
					lg_hex("patched_str=", (unsigned int)(seg[k] + start));
				}
			}
			hits++;
			scan = s + 8;
			if (hits >= 8) break;
		}
	}
	return hits;
}
static int on_module_start(SceModule2 *mod)
{
	if (mod && k_streq(mod->modname, "pspsys")) {
		lg_s("pspsys handler");
		lg_hex("text=", mod->text_addr);
		lg_hex("seg0=", mod->segmentaddr[0]);
		lg_hex("segsz0=", mod->segmentsize[0]);
		lg_hex("seg1=", mod->segmentaddr[1]);
		lg_hex("segsz1=", mod->segmentsize[1]);
		lg_hex("hit_count=", (unsigned int)patch_path_strings(mod));
		sceKernelDcacheWritebackAll();
		sceKernelIcacheInvalidateAll();
	}
	return prev_handler ? prev_handler(mod) : 0;
}

int module_start(SceSize args, void *argp)
{
	(void)args; (void)argp;
	if (busy) return 0;
	busy = 1;
	lg_s("=== P2CN patch v68 (path string patch) ===");
	prev_handler = sctrlHENSetStartModuleHandler(on_module_start);
	lg_s("handler set");
	lg_s("ready");
	return 0;
}

int module_stop(SceSize args, void *argp)
{
	(void)args; (void)argp;
	lg_s("stopped");
	return 0;
}
