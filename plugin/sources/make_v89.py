# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v70.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 70);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 89);')
src = src.replace('=== P2CN patch v70 (qfont port) ===',
                  '=== P2CN patch v89 (qfont full, fixed block) ===')
old = 'uid = sceKernelAllocPartitionMemory(2, "p2cnq", 0, BLOCK_SIZE, 0);'
new = 'uid = sceKernelAllocPartitionMemory(2, "p2cnq", 0, BLOCK_SIZE, (void *)0x08EA0000);'
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v89.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v89 written ok')
