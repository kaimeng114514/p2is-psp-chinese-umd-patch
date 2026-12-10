# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v215.c', encoding='utf-8').read()
src = src.replace('1, 215', '1, 216').replace('v215 (dump JP movie sectors to ms0)',
                                               'v216 (JP dump with pre-created fds)')
# add fd table + init function
src = src.replace('static int d_fd = -1, d_fi = -1;',
                  'static int d_fd = -1, d_fi = -1;\n'
                  'static int d_fds[CN_MOVIE_LBA_N];\n'
                  '\n'
                  'static void open_dump_files(void)\n'
                  '{\n'
                  '\tint i;\n'
                  '\tfor (i = 0; i < CN_MOVIE_LBA_N; i++) {\n'
                  '\t\tchar path[40];\n'
                  '\t\tconst char *pre = "ms0:/P2CN/jp/";\n'
                  '\t\tconst char *nm = cn_lba_name[i];\n'
                  '\t\tint k = 0, j;\n'
                  '\t\tfor (j = 0; pre[j]; j++) path[k++] = pre[j];\n'
                  '\t\tfor (j = 0; nm[j]; j++) path[k++] = nm[j];\n'
                  '\t\tpath[k] = 0;\n'
                  '\t\td_fds[i] = sceIoOpen(path, 0x601, 0777);\n'
                  '\t}\n'
                  '\tlg_hex("d_fd14=", (unsigned int)d_fds[14]);\n'
                  '\tlg_hex("d_fds=", (unsigned int)d_fds);\n'
                  '}\n')
# replace lazy open block inside matcher with fd lookup
old_open = '''					if (d_fd >= 0) sceIoClose(d_fd);
					d_fd = sceIoOpen(path, 0x601, 0777);
					d_fi = i;'''
new_open = '''					d_fd = d_fds[i];
					d_fi = i;'''
assert old_open in src
src = src.replace(old_open, new_open, 1)
# call open_dump_files at install time
src = src.replace('\td_orig = drv->funcs->IoDevctl;',
                  '\topen_dump_files();\n\td_orig = drv->funcs->IoDevctl;')
io.open(BASE + r'\main_v216.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v216 ok')
