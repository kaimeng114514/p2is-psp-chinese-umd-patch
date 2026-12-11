# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v231.c', encoding='utf-8').read()
src = src.replace('1, 231', '1, 232').replace('v231 (hook sceMpeg on its module start)',
                                               'v232 (poll for sceMpeg + log module names)')
# thread declarations
src = src.replace('static int on_module_start(SceModule2 *mod)',
'''static volatile int mp_done;

static int mp_try_install(void)
{
	unsigned int f = (unsigned int)sctrlHENFindFunction("sceMpeg", "sceMpeg", 0x682A619Bu);
	if (!f) f = (unsigned int)sctrlHENFindFunction("sceMpeg_library", "sceMpeg", 0x682A619Bu);
	if (!f) return 0;
	install_mp_hooks();
	mp_done = 1;
	lg_s("mp_late_hooked");
	return 1;
}

static int mp_poll_thread(SceSize a, void *b)
{
	int i;
	(void)a; (void)b;
	for (i = 0; i < 900; i++) {
		if (mp_done) break;
		if (mp_try_install()) break;
		sceKernelDelayThread(200000);
	}
	lg_s("mp_poll_end");
	return 0;
}

static int on_module_start(SceModule2 *mod)''', 1)
# log module names
src = src.replace('''	if (mod && k_streq(mod->modname, "sceMpeg")) {''','''	if (mod && mod_n < 120) {
		lg_s("mod:");
		lg_s(mod->modname);
		mod_n++;
	}
	if (mod && k_streq(mod->modname, "sceMpeg")) {''',1)
src = src.replace('static volatile int mp_done;','static volatile int mp_done;\nstatic volatile int mod_n;',1)
# start poll thread when pspsys handler runs
src = src.replace('''			install_mp_hooks();''','''			install_mp_hooks();
			{
				SceUID th = sceKernelCreateThread("mp_poll", mp_poll_thread, 0x20, 0x2000, 0, 0);
				if (th >= 0) sceKernelStartThread(th, 0, 0);
			}''',1)
io.open(BASE + r'\main_v232.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v232 ok')
