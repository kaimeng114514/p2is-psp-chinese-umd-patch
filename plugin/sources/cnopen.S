	.set noreorder
	.set noat

	.text
	.align 4
	.global cnopen_hook
	.ent cnopen_hook
cnopen_hook:
	addiu	$sp, $sp, -32
	sw	$ra, 28($sp)
	sw	$a0, 24($sp)
	sw	$a1, 20($sp)
	sw	$a2, 16($sp)
	sw	$t9, 12($sp)
	jal	cn_open_redirect
	nop
	beqz	$v0, 1f
	nop
	sw	$v0, 24($sp)
1:
	lw	$a0, 24($sp)
	lw	$a1, 20($sp)
	lw	$a2, 16($sp)
	lw	$t9, 12($sp)
	lw	$ra, 28($sp)
	addiu	$sp, $sp, 32
	jr	$t9
	nop
	.end cnopen_hook
