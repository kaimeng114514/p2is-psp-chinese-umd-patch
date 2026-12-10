	.set noreorder
	.set noat

	.text
	.align 4
	.global cn_dev_pre
	.ent cn_dev_pre
cn_dev_pre:
	addiu	$sp, $sp, -48
	sw	$ra, 44($sp)
	sw	$a0, 40($sp)
	sw	$a1, 36($sp)
	sw	$a2, 32($sp)
	sw	$a3, 28($sp)
	lw	$t0, 64($sp)
	sw	$t0, 24($sp)
	lw	$t0, 68($sp)
	sw	$t0, 20($sp)
	lw	$t0, 24($sp)
	sw	$t0, 16($sp)
	lw	$t0, 20($sp)
	sw	$t0, 20($sp)
	jal	cn_pre_setup
	nop
	move	$t9, $v0
	lw	$ra, 44($sp)
	addiu	$sp, $sp, 48
	jr	$t9
	nop
	.end cn_dev_pre

	.global cn_dev_post
	.ent cn_dev_post
cn_dev_post:
	addiu	$sp, $sp, -40
	sw	$ra, 36($sp)
	sw	$v0, 32($sp)
	move	$a0, $v0
	jal	cn_post_exec
	nop
	lw	$v0, 32($sp)
	lw	$ra, 36($sp)
	addiu	$sp, $sp, 40
	jr	$ra
	nop
	.end cn_dev_post
