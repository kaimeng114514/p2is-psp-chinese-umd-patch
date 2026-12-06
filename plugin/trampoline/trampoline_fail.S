/*
 * Diagnostic trampoline: always fails the file open.
 *
 * If the game still boots normally after this is installed, the patched import
 * stub is never executed (wrong module or wrong stub), and no amount of path
 * matching will ever fire.
 */

	.set	noreorder
	.set	noat

	.text
	.globl	tramp_start
tramp_start:
	lui	$t4, 0x0000		/* 0: hi(calls) */
	ori	$t4, $t4, 0x0000	/* 4: lo(calls) */
	lw	$t5, 0($t4)
	addiu	$t5, $t5, 1
	sw	$t5, 0($t4)

	li	$v0, -1			/* fail the open */
	jr	$ra
	nop

	.globl	tramp_end
tramp_end:
