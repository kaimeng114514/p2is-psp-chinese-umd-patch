# Build the user-mode trampoline blob and convert it to a C header.
CC=mipsel-linux-gnu-gcc
OBJCOPY=mipsel-linux-gnu-objcopy

$CC -march=mips32 -mno-abicalls -fno-pic -nostdlib -c trampoline.S -o trampoline.o
$OBJCOPY -O binary --only-section=.text trampoline.o trampoline.bin
ls -l trampoline.bin
