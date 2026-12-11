# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v231.c', encoding='utf-8').read()
src = src.replace('1, 231', '1, 233').replace('v231 (hook sceMpeg on its module start)',
                                               'v233 (safe poll thread for sceMpeg)')
src = src.replace('static int on_module_start(SceModule2 *mod)',
'''static volatile int mp_done;

static int mp_try_install(void)
{
	unsigned int f = (unsigned int)sctrlHENFindFunction("sceMpeg", "sceMpeg", 0x682A619Bu);
	if (!f) return 0;
	install_mp_hooks();
	mp_done = 1;
	return 1;
}

static int mp_poll_thread(SceSize a, void *b)
{
	int i;
	(void)a; (void)b;
	for (i = 0; i < 1200; i++) {
		if (mp_done) break;
		if (mp_try_install()) {
			lg_s("mp_late_hooked");
			break;
		}
		sceKernelDelayThread(200000);
	}
	lg_s("mp_poll_end");
	return 0;
}

static int on_module_start(SceModule2 *mod)''', 1)
src = src.replace('''			install_mp_hooks();''','''			install_mp_hooks();
			{
				SceUID th = sceKernelCreateThread("mp_poll", mp_poll_thread, 0x20, 0x2000, 0, 0);
				if (th >= 0) sceKernelStartThread(th, 0, 0);
			}''',1)
io.open(BASE + r'\main_v233.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v233 ok')
