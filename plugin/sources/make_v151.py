# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v149.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 149);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 151);')
src = src.replace('=== P2CN patch v149 (+ 0x416480 text table) ===',
                  '=== P2CN patch v151 (content-checked box rewrite) ===')

anchor = '\t\t\tsceKernelDcacheWritebackAll();'
idx = src.index(anchor)
w = []
def add(v): w.append(v)
# t0 = cn1
add(0x3C080000)  # placeholder hi
add(0x35080000)
add(0x1488000B)  # bne a0,t0,check2
add(0x00000000)
add(0x8C890000)  # lw t1,0(a0)
add(0x3C0A2201)  # lui t2,0x2201
add(0x354A4D01)  # ori t2,0x4D01
add(0x148A0014)  # bne t1,t2,back2
add(0x00000000)
add(0x3C0903FF)  # lui t1,0x03FF
add(0x3529A50B)  # ori t1,0xA50B
add(0xAC890000)  # sw t1,0(a0)
add(0)           # j back2 (placeholder)
add(0x00000000)
# check2
add(0x3C080000)
add(0x35080000)
add(0x1488000B)  # bne a0,t0,back2
add(0x00000000)
add(0x8C890000)
add(0x3C0A2201)
add(0x354A2201)
add(0x148A0006)  # bne t1,t2,back2
add(0x00000000)
add(0x3C0903FF)
add(0x3529DB0E)
add(0xAC890000)
add(0)           # j back2
add(0x00000000)
# back2
add(0)           # orig[0]
add(0)           # j orig+4
add(0x00000000)

hook_lines = []
hook_lines.append('\t\t\t{')
hook_lines.append('\t\t\t\tunsigned int orig3 = base + 0x20630u;')
hook_lines.append('\t\t\t\tunsigned int c1 = base + 0x654464u;')
hook_lines.append('\t\t\t\tunsigned int c2 = base + 0x6544E4u;')
hook_lines.append('\t\t\t\tvolatile unsigned int *hx = (volatile unsigned int *)((unsigned int)img + 0xED00u);')
for i, v in enumerate(w):
    hook_lines.append('\t\t\t\thx[%d] = 0x%08Xu;' % (i, v))
# fix placeholders
fix = [
    (0, '0x3C080000u | ((c1 >> 16) & 0xFFFFu)'),
    (1, '0x35080000u | (c1 & 0xFFFFu)'),
    (12, '0x08000000u | (((orig3 + 112u) >> 2) & 0x03FFFFFFu)'),
    (14, '0x3C080000u | ((c2 >> 16) & 0xFFFFu)'),
    (15, '0x35080000u | (c2 & 0xFFFFu)'),
    (26, '0x08000000u | (((orig3 + 112u) >> 2) & 0x03FFFFFFu)'),
    (28, '*(volatile unsigned int *)orig3'),
    (29, '0x08000000u | (((orig3 + 4u) >> 2) & 0x03FFFFFFu)'),
]
for i, expr in fix:
    hook_lines[i + 5] = '\t\t\t\thx[%d] = %s;' % (i, expr)
hook_lines.append('\t\t\t\t*(volatile unsigned int *)orig3 = 0x08000000u | (((unsigned int)hx >> 2) & 0x03FFFFFFu);')
hook_lines.append('\t\t\t\tlg_hex("txtfix2=", (unsigned int)hx);')
hook_lines.append('\t\t\t}')
hook = '\n'.join(hook_lines) + '\n'
src = src[:idx] + hook + src[idx:]
io.open(BASE + r'\main_v151.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v151 written ok')
