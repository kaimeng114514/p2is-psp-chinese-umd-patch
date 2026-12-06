# 05 · 没有 devkitPro 时如何构建 PSP kernel PRX

devkitPro 的包服务器（`pkg.devkitpro.org`）在国内直连 403，GitHub Release 下载速度
约 0.03 MB/s，pspdev 官方 release 也只提供 Linux/macOS。

本项目用下面这套"土制工具链"在 Windows 上完整跑通，产物在真机（PRO-B10）上加载成功。

## 1. 环境

- WSL2 + Ubuntu 24.04（`wsl --import` 导入 ubuntu-base rootfs 即可，不需要重启）
- `apt install gcc-mipsel-linux-gnu binutils-mipsel-linux-gnu build-essential python3`

> 注意：`-msoft-float` 会触发 glibc 的 `stubs-o32_soft.h` 缺失，**不要加**。
> 代码里不要用浮点即可。

## 2. 取 pspsdk 源码（只用头文件和工具源码）

```
git clone --depth 1 https://github.com/pspdev/pspsdk
```

需要的部分：

- `src/**/*.h` → 汇总成 include 目录（132 个头文件）
- `src/base/pspimport.s`（导入桩宏）、`src/base/linkfile.prx.in`（链接脚本）
- `src/modinfo/modinfo.S`（`__lib_ent_top` / `__lib_stub_top` 等符号）
- `src/tools/psp-prxgen.c`、`psp-fixup-imports.c`、`sha1.c`

## 3. 构建宿主工具

```
cd pspsdk/tools
printf '#define HAVE_STDINT_H 1\n#define HAVE_INTTYPES_H 1\n' > config.h
gcc -O2 -I. -o psp-prxgen psp-prxgen.c
gcc -O2 -I. -o psp-fixup-imports psp-fixup-imports.c sha1.c
```

## 4. 链接脚本的两处修正

`linkfile.prx.in` 第一行是 `OUTPUT_FORMAT("elf32-littlemips", ...)`（跨两行）+
`OUTPUT_ARCH(mips:allegrex)`。通用 binutils 不认识这两个名字，直接删掉第 2–4 行：

```
tr -d '\r' < linkfile.prx.in | sed 's#@PSPDEV_LIBDIR@#/root/lib#' | sed '2,4d' > linkfile.prx
```

（PS 里生成的文件可能是 CRLF，必须去掉，否则 ld 报 `syntax error`。）

## 5. 编译

```
CC=mipsel-linux-gnu-gcc
CFLAGS="-O2 -G0 -Wall -fno-pic -mno-abicalls -march=mips32 -fno-stack-protector -ffreestanding"
$CC $CFLAGS -D_PSP_FW_VERSION=660 -Iinclude -c main.c -o main.o
$CC $CFLAGS -Iinclude -Isrc/base -c imports.S -o imports.o
$CC $CFLAGS -c src/modinfo/modinfo.S -o modinfo.o
$CC -nostdlib -nostartfiles -Wl,-q -Wl,--build-id=none -T linkfile.prx -o mod.elf main.o imports.o modinfo.o
```

关键点：

- `-G0`：不要 GP 相对寻址
- `-mno-abicalls -fno-pic`：PSP 代码模型
- `-fno-stack-protector`：Ubuntu 的 gcc 默认开栈保护，会引用不存在的 `__stack_chk_guard`
- `-Wl,--build-id=none`：否则 `.text` 不从 0 开始，prxgen 会报
  `Error, ELF not loaded to address 0`
- `-Wl,-q`：保留重定位，prxgen 需要

## 6. prxgen 的一个 patch

`psp-prxgen.c` 的 `remove_weak_relocs()` 会删掉"符号段索引为 0"的重定位。
现代 binutils 会把 `.lib.stub` 里指向 0 的指针重定位优化成 NULL 符号引用，
于是 `.lib.stub` 的 `nids` / `funcs` 指针**丢失重定位**，加载后指向错误地址。

补丁（把 R_MIPS_32 排除在外）：

```c
if ((LH(pSymData[iSymbol].st_shndx) == 0 &&
     ELF32_R_TYPE(LW(pInRel->r_info)) != R_MIPS_32) ||
    ELF32_R_TYPE(LW(pInRel->r_info)) == R_MIPS_PC16 ||
    ELF32_R_TYPE(LW(pInRel->r_info)) == R_MIPS_GPREL16)
```

改完重新 `gcc -O2 -I. -o psp-prxgen psp-prxgen.c`。

## 7. 出 PRX

```
mipsel-linux-gnu-objcopy -R .reginfo -R .MIPS.abiflags mod.elf mod_stripped.elf
./psp-fixup-imports mod_stripped.elf
./psp-prxgen mod_stripped.elf mod.prx
```

`objcopy` 去掉的两个节是给宿主链接器看的，留着会让 prxgen 产出多余节。

## 8. 自检

```
mipsel-linux-gnu-readelf -h mod.prx        # Type = Processor Specific (ffa0)
mipsel-linux-gnu-objdump -s -j .lib.stub mod.prx
mipsel-linux-gnu-objdump -s -j .rel.lib.stub mod.prx   # 每个 20 字节条目应有 3 条重定位
```

对比一个"已知能用的"插件（例如记忆棒里的 `pspstates_kai.prx`）是最快的验证方法。

## 9. 导入桩写法

```asm
	.set noreorder
#include "pspimport.s"

	IMPORT_START "SystemCtrlForKernel",0x00090000
	IMPORT_FUNC  "SystemCtrlForKernel",0x78E46415,sctrlHENFindDriver
	IMPORT_FUNC  "SystemCtrlForKernel",0x159AF5CC,sctrlHENFindFunction

	IMPORT_START "IoFileMgrForKernel",0x00090000
	IMPORT_FUNC  "IoFileMgrForKernel",0x109F50BC,sceIoOpen
```

NID 可以从 pspsdk 的 `src/{kernel,user}/*.S` 里查到，也可以按
`SHA1(函数名)` 前 4 字节小端自行计算。

## 10. 踩过的坑

| 现象 | 原因 |
|---|---|
| `linkfile.prx:2: syntax error` | CRLF 或 `OUTPUT_FORMAT` 跨行没删干净 |
| `undefined reference to __stack_chk_guard` | 没加 `-fno-stack-protector` |
| `Error, ELF not loaded to address 0 (00000030)` | 有 `.note.gnu.build-id` 占了地址 0，加 `--build-id=none` |
| `ld: target elf32-littlemips not found` | 链接脚本的 `OUTPUT_FORMAT` 名字与通用 binutils 不符，删掉 |
| 插件加载后立刻崩 | 跳板放在 `.bss` 不可执行；放 `.text` 并刷 I-cache |
| 日志写完就崩 | 钩子函数里用被钩的 `sceIoOpen` 写日志 → 递归 |
