#!/bin/bash
# Build the P2CN redirect plugin PRX (v174: + cnopen.S open hook)
set -e

PSPSDK=${PSPSDK:-/root/pspsdk}
SRC=${SRC:-/root/p2cn}
OUT=${OUT:-/root/p2cn}
CC=mipsel-linux-gnu-gcc
INC=$PSPSDK/include
BASE=$PSPSDK/src/base
TOOLS=$PSPSDK/tools

CFLAGS="-O2 -G0 -Wall -fno-pic -mno-abicalls -march=mips32 -fno-stack-protector -ffreestanding"

cd "$SRC"

$CC $CFLAGS -D_PSP_FW_VERSION=661 -I$INC -c main.c -o main.o
$CC $CFLAGS -I$INC -I$BASE -c imports.S -o imports.o
$CC $CFLAGS -c cnopen.S -o cnopen.o
$CC $CFLAGS -c $PSPSDK/src/modinfo/modinfo.S -o modinfo.o

$CC -nostdlib -nostartfiles -Wl,-q -Wl,--build-id=none -T "$OUT/linkfile.prx" -o p2cn.elf main.o imports.o cnopen.o modinfo.o

mipsel-linux-gnu-objcopy -R .reginfo -R .MIPS.abiflags p2cn.elf p2cn_stripped.elf

$TOOLS/psp-fixup-imports p2cn_stripped.elf
$TOOLS/psp-prxgen p2cn_stripped.elf p2cn.prx

ls -l p2cn.prx
