	.set noreorder
	.set noat

	.text
	.align 4
	.global cn_devctl_hook
	.ent cn_devctl_hook
cn_devctl_hook:
	addiu	$sp, $sp, -64
	sw	$ra, 60($sp)
	sw	$a0, 56($sp)
	sw	$a1, 52($sp)
	sw	$a2, 48($sp)
	sw	$a3, 44($sp)
	lw	$t0, 80($sp)
	sw	$t0, 40($sp)
	lw	$t0, 84($sp)
	sw	$t0, 36($sp)
	lw	$t0, 40($sp)
	sw	$t0, 16($sp)
	lw	$t0, 36($sp)
	sw	$t0, 20($sp)
	jal	cn_devctl_log
	nop
	lw	$a0, 56($sp)
	lw	$a1, 52($sp)
	lw	$a2, 48($sp)
	lw	$a3, 44($sp)
	.global cn_devctl_syscall
cn_devctl_syscall:
	syscall	0
	lw	$ra, 60($sp)
	addiu	$sp, $sp, 64
	jr	$ra
	nop
	.end cn_devctl_hook
