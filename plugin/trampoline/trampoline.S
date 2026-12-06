/*
 * P2CN user-mode trampoline for sceIoOpen redirection.
 *
 * The kernel plugin copies this blob into USER memory, patches the two
 * lui/ori immediate pairs with the absolute addresses of the path string and
 * of the saved original stub, then rewrites the game module's sceIoOpen import
 * stub to "j trampoline".
 *
 * Register usage: only t0-t3 and t9 are touched (all caller-saved), so a0/a1/a2
 * arrive intact and the original call still works.  No stack is used and ra is
 * never modified, so the trampoline can tail-jump straight into the saved stub.
 */

	.set	noreorder
	.set	noat

	.text
	.globl	tramp_start
tramp_start:

	/* --- patched at install time --- */
	lui	$t0, 0x0000		/* hi(cn_path)  */
	ori	$t0, $t0, 0x0000	/* lo(cn_path)  */
	lui	$t9, 0x0000		/* hi(orig_stub)*/
	ori	$t9, $t9, 0x0000	/* lo(orig_stub)*/

	move	$t1, $a0		/* scan pointer */

find:
	lbu	$t2, 0($t1)
	beq	$zero, $t2, call_orig
	nop
	li	$t3, 0x50		/* 'P' */
	bne	$t2, $t3, find_next
	nop

	lbu	$t2, 1($t1)
	li	$t3, 0x32		/* '2' */
	bne	$t2, $t3, find_next
	nop
	lbu	$t2, 2($t1)
	li	$t3, 0x50		/* 'P' */
	bne	$t2, $t3, find_next
	nop
	lbu	$t2, 3($t1)
	li	$t3, 0x54		/* 'T' */
	bne	$t2, $t3, find_next
	nop
	lbu	$t2, 4($t1)
	li	$t3, 0x5F		/* '_' */
	bne	$t2, $t3, find_next
	nop
	lbu	$t2, 5($t1)
	li	$t3, 0x41		/* 'A' */
	bne	$t2, $t3, find_next
	nop
	lbu	$t2, 6($t1)
	li	$t3, 0x4C		/* 'L' */
	bne	$t2, $t3, find_next
	nop
	lbu	$t2, 7($t1)
	li	$t3, 0x4C		/* 'L' */
	bne	$t2, $t3, find_next
	nop

	move	$a0, $t0		/* swap in the memory-stick path */
	b	call_orig
	nop

find_next:
	addiu	$t1, $t1, 1
	b	find
	nop

call_orig:
	jr	$t9			/* tail-jump into the saved original stub */
	nop

	.globl	tramp_end
tramp_end:
