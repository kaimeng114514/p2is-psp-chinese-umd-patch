	.set noreorder
	.set noat

	.text
	.align 4
	.global cn_kopen_hook
	.ent cn_kopen_hook
cn_kopen_hook:
	addiu	$sp, $sp, -32
	sw	$ra, 28($sp)
	sw	$a0, 24($sp)
	sw	$a1, 20($sp)
	sw	$a2, 16($sp)
	jal	cn_open_redirect
	nop
	beqz	$v0, 1f
	nop
	sw	$v0, 24($sp)
1:
	lw	$a0, 24($sp)
	lw	$a1, 20($sp)
	lw	$a2, 16($sp)
	lw	$ra, 28($sp)
	addiu	$sp, $sp, 32
	la	$t0, kopen_tramp
	jr	$t0
	nop
	.end cn_kopen_hook

	.bss
	.align 4
	.global kopen_saved
kopen_saved:
	.space 8
	.global kopen_after
	.align 4
kopen_after:
	.space 4
	.align 4
	.global kopen_tramp
kopen_tramp:
	.space 32
