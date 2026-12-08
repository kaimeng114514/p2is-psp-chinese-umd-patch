# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v127.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 127);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 128);')
src = src.replace('=== P2CN patch v127 (+ 0x416480 text table) ===',
                  '=== P2CN patch v128 (draw descriptor logger) ===')

old = '\t\tlg_hex("extra5e=", (unsigned int)CN_EXTRA5E_RUNS);'
new = ('\t\tlg_hex("extra5e=", (unsigned int)CN_EXTRA5E_RUNS);\n'
       '\t\t/* instrument: log draws with page>=13 (text pages) */\n'
       '\t\t{\n'
       '\t\t\tunsigned int hook = (unsigned int)img + 0x3BC0u;\n'
       '\t\t\tunsigned int scratch = (unsigned int)img + 0xF000u;\n'
       '\t\t\tvolatile unsigned int *stub = (volatile unsigned int *)((unsigned int)img + 0xE000u);\n'
       '\t\t\tstub[0] = 0x8C880000u;                    /* lw t0,0(a0) */\n'
       '\t\t\tstub[1] = 0x2C09000Du;                    /* sltiu t1,t0,13 */\n'
       '\t\t\tstub[2] = 0x1420000Du;                    /* bnez t1,+13 -> jump */\n'
       '\t\t\tstub[3] = 0x00000000u;\n'
       '\t\t\tstub[4] = 0x8C8A0004u;                    /* lw t2,4(a0) */\n'
       '\t\t\tstub[5] = 0x3C0B0000u | ((scratch >> 16) & 0xFFFFu);\n'
       '\t\t\tstub[6] = 0x356B0000u | (scratch & 0xFFFFu);\n'
       '\t\t\tstub[7] = 0x8D6C0000u;                    /* lw t4,0(t3) */\n'
       '\t\t\tstub[8] = 0x318C00FFu;                    /* andi t4,0xFF */\n'
       '\t\t\tstub[9] = 0x000C68C0u;                    /* sll t5,t4,3 */\n'
       '\t\t\tstub[10] = 0x016D6821u;                   /* addu t5,t5,t3 */\n'
       '\t\t\tstub[11] = 0xADA80010u;                   /* sw t0,0x10(t5) */\n'
       '\t\t\tstub[12] = 0xADAA0014u;                   /* sw t2,0x14(t5) */\n'
       '\t\t\tstub[13] = 0xADBF0018u;                   /* sw ra,0x18(t5) */\n'
       '\t\t\tstub[14] = 0x258C0001u;                   /* addiu t4,t4,1 */\n'
       '\t\t\tstub[15] = 0x318C00FFu;                   /* andi t4,0xFF */\n'
       '\t\t\tstub[16] = 0xAD6C0000u;                   /* sw t4,0(t3) */\n'
       '\t\t\tstub[17] = 0x3C0E0000u | ((hook >> 16) & 0xFFFFu);\n'
       '\t\t\tstub[18] = 0x35CE0000u | (hook & 0xFFFFu);\n'
       '\t\t\tstub[19] = 0x01C00008u;                   /* jr t6 */\n'
       '\t\t\tstub[20] = 0x00000000u;\n'
       '\t\t\t*(volatile unsigned int *)(scratch) = 0;\n'
       '\t\t\t*(volatile unsigned int *)(base + 0x8F6Cu) =\n'
       '\t\t\t\t0x08000000u | (((unsigned int)stub >> 2) & 0x03FFFFFFu);\n'
       '\t\t\tlg_hex("stub128=", (unsigned int)stub);\n'
       '\t\t\tlg_hex("scr128=", scratch);\n'
       '\t\t}')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v128.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v128 written ok')
