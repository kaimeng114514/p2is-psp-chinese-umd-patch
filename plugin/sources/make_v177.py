# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v176.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 176);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 177);')
src = src.replace('=== P2CN patch v176 (kernel hook installed at pspsys start) ===',
                  '=== P2CN patch v177 (kernel hook, fixed order) ===')

start_marker = '/* ---- kernel-level movie open interception (v175) ---- */'
end_marker = 'int module_start(SceSize args, void *argp)'
i = src.find(start_marker)
j = src.find(end_marker)
assert i > 0 and j > i
block = src[i:j]
src = src[:i] + src[j:]
k = src.find('static int on_module_start(SceModule2 *mod)')
assert k > 0
src = src[:k] + block + '\n' + src[k:]
io.open(BASE + r'\main_v177.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v177 written ok')
