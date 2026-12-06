# -*- coding: utf-8 -*-
"""Generate main_v49.c: fix sceKernelAllocPartitionMemory (type is an enum, not alignment)."""
import os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v48.c'), encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 48);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 49);')
src = src.replace('=== P2CN patch v48 (user trampoline) ===',
                  '=== P2CN patch v49 (user trampoline) ===')

# the third argument is PspSysMemBlockTypes: 0 = Low, 1 = High, 2 = Addr
src = src.replace(
    '\tuid = sceKernelAllocPartitionMemory(2 /* USER */, "p2cn", 0x100, BLOCK_SIZE, 0);',
    '\tuid = sceKernelAllocPartitionMemory(2 /* USER */, "p2cn", 0 /* PSP_SMEM_Low */, BLOCK_SIZE, 0);')

# extra sanity logging for the block address
src = src.replace(
    '\tblock = (unsigned char *)sceKernelGetBlockHeadAddr(uid);\n\tlg_hex("block=", (unsigned int)block);\n\tif (!block) return 1;',
    '\tblock = (unsigned char *)sceKernelGetBlockHeadAddr(uid);\n\tlg_hex("block=", (unsigned int)block);\n\tif (!block) return 1;\n'
    '\tif ((unsigned int)block < 0x08800000u || (unsigned int)block >= 0x0A000000u) {\n'
    '\t\tlg_s("block not in user space - aborting");\n'
    '\t\treturn 1;\n'
    '\t}')

open(os.path.join(base, 'main_v49.c'), 'w', encoding='utf-8').write(src)
print('written main_v49.c')
