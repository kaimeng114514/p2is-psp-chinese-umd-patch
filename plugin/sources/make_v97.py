# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v96.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 96);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 97);')
src = src.replace('=== P2CN patch v96 (late alloc + retarget) ===',
                  '=== P2CN patch v97 (staged apply + logs) ===')

old = ('\tfor (i = 0; i < CN_IMG_SIZE; i++) img[i] = cn_img[i];\n'
       '\tfor (i = 0; i < CN_DIFF_COUNT; i++) {\n'
       '\t\tunsigned int val = retarget(cn_diff_val[i], shift);\n'
       '\t\t*(volatile unsigned int *)(base + cn_diff_off[i]) = val;\n'
       '\t\tn++;\n'
       '\t}\n'
       '\tsceKernelDcacheWritebackAll();\n'
       '\tsceKernelIcacheInvalidateAll();\n'
       '\tlg_hex("diff_words=", (unsigned int)n);\n'
       '\treturn n;')
new = ('\tlg_s("copy_start");\n'
       '\tfor (i = 0; i < CN_IMG_SIZE; i++) img[i] = cn_img[i];\n'
       '\tlg_s("copy_done");\n'
       '\t/* stage 1: code (text) diffs only */\n'
       '\tfor (i = 0; i < CN_DIFF_COUNT; i++) {\n'
       '\t\tunsigned int off = cn_diff_off[i];\n'
       '\t\tif (off < 0x391C1Cu) {\n'
       '\t\t\t*(volatile unsigned int *)(base + off) = retarget(cn_diff_val[i], shift);\n'
       '\t\t\tn++;\n'
       '\t\t}\n'
       '\t}\n'
       '\tlg_hex("text_words=", (unsigned int)n);\n'
       '\tsceKernelDcacheWritebackAll();\n'
       '\tsceKernelIcacheInvalidateAll();\n'
       '\tlg_s("text_flushed");\n'
       '\t/* stage 2: data (rodata / gap) diffs */\n'
       '\tfor (i = 0; i < CN_DIFF_COUNT; i++) {\n'
       '\t\tunsigned int off = cn_diff_off[i];\n'
       '\t\tif (off >= 0x391C1Cu) {\n'
       '\t\t\t*(volatile unsigned int *)(base + off) = retarget(cn_diff_val[i], shift);\n'
       '\t\t\tn++;\n'
       '\t\t}\n'
       '\t}\n'
       '\tlg_hex("all_words=", (unsigned int)n);\n'
       '\tsceKernelDcacheWritebackAll();\n'
       '\tsceKernelIcacheInvalidateAll();\n'
       '\tlg_s("all_flushed");\n'
       '\treturn n;')
assert old in src, 'apply block not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v97.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v97 written ok')
