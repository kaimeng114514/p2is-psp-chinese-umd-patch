	.set noreorder
	.set noat

	.text
	.align 4
	.global cn_read_pre
	.ent cn_read_pre
cn_read_pre:
	addiu	$sp, $sp, -40
	sw	$ra, 36($sp)
	sw	$a0, 32($sp)
	sw	$a1, 28($sp)
	sw	$a2, 24($sp)
	jal	cn_read_hook
	nop
	lw	$ra, 36($sp)
	addiu	$sp, $sp, 40
	jr	$ra
	nop
	.end cn_read_pre
