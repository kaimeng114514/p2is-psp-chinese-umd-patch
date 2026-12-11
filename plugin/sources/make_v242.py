# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 242').replace('v226 (keep driver ret; gallery fix)',
                                               'v242 (probe kernel syscall table)')
extra = r'''
/* ---- probe syscall table (v242, read-only) ---- */
static volatile int st_probed;

static void probe_syscall_table(void)
{
	unsigned int base, v, i;
	st_probed = 1;
	/* candidate syscall-table bases in kernel memory */
	{
		unsigned int bases[4] = { 0x88000000u, 0x88004000u, 0x88008000u, 0x8800C000u };
		for (i = 0; i < 4; i++) {
			base = bases[i];
			lg_hex("st_base=", base);
			lg_hex("st_w0=", *(volatile unsigned int *)base);
			lg_hex("st_w1=", *(volatile unsigned int *)(base + 4));
		}
	}
	/* syscall 0x24e7 entry under each candidate base */
	{
		unsigned int idx = 0x24E7u * 4u;
		unsigned int bases[4] = { 0x88000000u, 0x88004000u, 0x88008000u, 0x8800C000u };
		for (i = 0; i < 4; i++) {
			base = bases[i] + idx;
			lg_hex("st_ent=", base);
			if (base >= 0x88000000u && base < 0x88400000u) {
				v = *(volatile unsigned int *)base;
				lg_hex("st_val=", v);
				if (v >= 0x88000000u && v < 0x88400000u) {
					lg_hex("st_code=", *(volatile unsigned int *)v);
				}
			}
		}
	}
}
'''
marker = 'static int cn_umd_devctl('
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
old = '''			if (off >= s && off < e) {'''
new = '''			if (off >= s && off < e) {
				if (!st_probed) probe_syscall_table();'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v242.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v242 ok')
