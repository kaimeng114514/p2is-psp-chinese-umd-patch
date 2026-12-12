	.set noreorder
	.set noat
	.text

# Trampoline stubs for sceMpeg API hooking.
# Each stub:
#   1. saves ra + a0..a3
#   2. calls log_call(id, a0, a1, a2)
#   3. restores a0..a3, sets ra to label 1, executes saved original
#      instructions, jumps to target (= original address + 8)
#   4. at label 1 logs the return value and returns to the real caller
#
# orig0/orig1/target are data words patched at runtime by C code.

.macro HOOKSTUB name, id
	.globl \name
\name:
	addiu	$sp, $sp, -48
	sw	$ra, 44($sp)
	sw	$a0, 40($sp)
	sw	$a1, 36($sp)
	sw	$a2, 32($sp)
	sw	$a3, 28($sp)
	li	$t0, \id
	move	$a0, $t0
	lw	$a1, 40($sp)
	lw	$a2, 36($sp)
	lw	$a3, 32($sp)
	jal	log_call
	nop
	lw	$a0, 40($sp)
	lw	$a1, 36($sp)
	lw	$a2, 32($sp)
	lw	$a3, 28($sp)
	la	$t0, 1f
	move	$ra, $t0
	.word	0x00000000		# patched: orig0
	.word	0x00000000		# patched: orig1
	j	\name\()_target
	nop
1:
	sw	$v0, 24($sp)
	li	$t0, \id + 100
	move	$a0, $t0
	move	$a1, $v0
	jal	log_ret
	nop
	lw	$v0, 24($sp)
	lw	$ra, 44($sp)
	addiu	$sp, $sp, 48
	jr	$ra
	nop
	.data
	.globl \name\()_0
\name\()_0:
	.word	0
	.globl \name\()_1
\name\()_1:
	.word	0
	.globl \name\()_target
\name\()_target:
	.word	0
	.text
.endm

	HOOKSTUB hook_mpeginit, 1
	HOOKSTUB hook_mpegcreate, 2
	HOOKSTUB hook_qso, 3
	HOOKSTUB hook_qss, 4
	HOOKSTUB hook_getavcau, 5
	HOOKSTUB hook_avcdecode, 6
	HOOKSTUB hook_ringput, 7
	HOOKSTUB hook_ringconstruct, 8
	HOOKSTUB hook_ioopen_async, 9
