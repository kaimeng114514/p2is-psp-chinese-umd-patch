# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v99.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 99);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 100);')
src = src.replace('=== P2CN patch v99 (text diffs + CN table) ===',
                  '=== P2CN patch v100 (qfont entry counter) ===')

old = ('\tlg_hex("all_words=", (unsigned int)n);\n'
       '\tsceKernelDcacheWritebackAll();\n'
       '\tsceKernelIcacheInvalidateAll();\n'
       '\tlg_s("all_flushed");\n'
       '\treturn n;')
new = ('\tlg_hex("all_words=", (unsigned int)n);\n'
       '\t/* instrumentation: count .qfont hook entries (draw thunk at 0x8F6C) */\n'
       '\t{\n'
       '\t\tunsigned int hook = (unsigned int)img + 0x3BC0u;   /* base+0x6A05C0 */\n'
       '\t\tunsigned int scratch = (unsigned int)img + 0xF000u;\n'
       '\t\tunsigned int *stub = (unsigned int *)((unsigned int)img + 0xE000u);\n'
       '\t\tstub[0] = 0x3C080000u | ((scratch >> 16) & 0xFFFFu);\n'
       '\t\tstub[1] = 0x35080000u | (scratch & 0xFFFFu);\n'
       '\t\tstub[2] = 0x8D090000u;\n'
       '\t\tstub[3] = 0x25290001u;\n'
       '\t\tstub[4] = 0xAD090000u;\n'
       '\t\tstub[5] = 0x08000000u | ((hook >> 2) & 0x03FFFFFFu);\n'
       '\t\tstub[6] = 0x00000000u;\n'
       '\t\t*(volatile unsigned int *)(scratch) = 0;\n'
       '\t\t*(volatile unsigned int *)(base + 0x8F6Cu) = 0x08000000u | (((unsigned int)stub >> 2) & 0x03FFFFFFu);\n'
       '\t\tlg_hex("stub=", (unsigned int)stub);\n'
       '\t\tlg_hex("scratch=", scratch);\n'
       '\t\tlg_hex("hook=", hook);\n'
       '\t}\n'
       '\tsceKernelDcacheWritebackAll();\n'
       '\tsceKernelIcacheInvalidateAll();\n'
       '\tlg_s("all_flushed");\n'
       '\treturn n;')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v100.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v100 written ok')
