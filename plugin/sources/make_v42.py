# -*- coding: utf-8 -*-
"""Generate main_v42.c: search the syscall table using several address aliases."""
import os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v41.c'), encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 41);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 42);')
src = src.replace('=== P2CN patch v41 (syscall table discovery) ===',
                  '=== P2CN patch v42 (alias search) ===')

old = src[src.index('static unsigned int find_table'):src.index('/* ---------- module entry ---------- */')]
new = '''static const unsigned int *alias_candidates(unsigned int f, unsigned int *out)
{
	out[0] = f;
	out[1] = f & 0x7FFFFFFFu;
	out[2] = f - 0x80000000u;
	out[3] = (f & 0x7FFFFFFFu) + 1;
	out[4] = f + 1;
	out[5] = (f & 0x0FFFFFFFu);          /* masked form used by sctrlHENPatchSyscall */
	return out;
}

static unsigned int find_table(unsigned int n1, unsigned int n2)
{
	unsigned int addr;
	unsigned int ao[6], ar[6];
	int i, j;
	unsigned int found = 0;

	alias_candidates((unsigned int)real_open, ao);
	alias_candidates((unsigned int)real_read, ar);

	for (addr = KSEG_START; addr < KSEG_START + KSEG_SIZE; addr += 4) {
		unsigned int val = *(volatile unsigned int *)addr;
		for (i = 0; i < 6; i++) {
			if (val != ao[i]) continue;
			{
				unsigned int base = addr - n1 * 4u;
				unsigned int *p;
				if (base & 0xF) continue;
				if (base < KSEG_START || base >= KSEG_START + KSEG_SIZE) continue;
				p = (unsigned int *)base;
				for (j = 0; j < 6; j++) {
					if (p[n2] == ar[j]) {
						lg_hex("HIT alias i=", (unsigned int)i);
						lg_hex("  realias j=", (unsigned int)j);
						lg_hex("  addr=", addr);
						lg_hex("  base=", base);
						found = base;
						if (j == 0) return base;
					}
				}
			}
		}
	}
	return found;
}

'''
src = src.replace(old, new)
open(os.path.join(base, 'main_v42.c'), 'w', encoding='utf-8').write(src)
print('written main_v42.c')
