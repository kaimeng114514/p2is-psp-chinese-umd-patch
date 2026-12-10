	.set noreorder
	.set noat

	.text
	.align 4
	.global cn_dc_pre
	.ent cn_dc_pre
cn_dc_pre:
	addiu	$sp, $sp, -56
	sw	$ra, 52($sp)
	sw	$a0, 48($sp)
	sw	$a1, 44($sp)
	sw	$a2, 40($sp)
	sw	$a3, 36($sp)
	lw	$t0, 72($sp)
	sw	$t0, 32($sp)
	lw	$t0, 76($sp)
	sw	$t0, 28($sp)
	lw	$t0, 32($sp)
	sw	$t0, 16($sp)
	lw	$t0, 28($sp)
	sw	$t0, 20($sp)
	jal	cn_dc_hook
	nop
	sw	$v0, 24($sp)
	lw	$v0, 24($sp)
	lw	$ra, 52($sp)
	addiu	$sp, $sp, 56
	jr	$ra
	nop
	.end cn_dc_pre
