	.set noreorder
	.set noat

	.text
	.align 4
	.global cn_fopen_pre
	.ent cn_fopen_pre
cn_fopen_pre:
	addiu	$sp, $sp, -32
	sw	$ra, 28($sp)
	sw	$a0, 24($sp)
	sw	$a1, 20($sp)
	jal	cn_fopen_hook
	nop
	lw	$ra, 28($sp)
	addiu	$sp, $sp, 32
	jr	$ra
	nop
	.end cn_fopen_pre
