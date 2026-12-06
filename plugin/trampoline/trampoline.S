/*
 * P2CN user-mode trampoline (v2, instrumented).
 *
 * Installed into USER memory by the kernel plugin.  The game module's
 * sceIoOpen import stub is rewritten to "j trampoline".
 *
 * Instrumentation (all in the same user block, patched at install time):
 *   calls_cnt   - incremented on every entry
 *   redir_cnt   - incremented when the path matched and was replaced
 *   last_path   - first 63 bytes of the incoming path (for the log)
 *
 * Register budget: t0-t9 only (all caller-saved).  a0/a1/a2 stay intact, ra is
 * never touched, no stack is used.
 */

	.set	noreorder
	.set	noat

	.text
	.globl	tramp_start
tramp_start:
	/* --- patched immediates (absolute addresses) --- */
	lui	$t0, 0x0000		/*  0: hi(cn_path)   */
	ori	$t0, $t0, 0x0000	/*  4: lo(cn_path)   */
	lui	$t9, 0x0000		/*  8: hi(orig_stub) */
	ori	$t9, $t9, 0x0000	/* 12: lo(orig_stub) */
	lui	$t4, 0x0000		/* 16: hi(calls)     */
	ori	$t4, $t4, 0x0000	/* 20: lo(calls)     */
	lui	$t6, 0x0000		/* 24: hi(last_path) */
	ori	$t6, $t6, 0x0000	/* 28: lo(last_path) */
	lui	$t8, 0x0000		/* 32: hi(redir)     */
	ori	$t8, $t8, 0x0000	/* 36: lo(redir)     */

	lw	$t5, 0($t4)
	addiu	$t5, $t5, 1
	sw	$t5, 0($t4)

	beq	$a0, $zero, call_orig	/* defensive: never deref NULL */
	nop

	/* copy up to 63 bytes of the path */
	move	$t5, $a0
	li	$t7, 63
copy:
	lbu	$t3, 0($t5)
	sb	$t3, 0($t6)
	beq	$zero, $t3, copy_done
	nop
	addiu	$t5, $t5, 1
	addiu	$t6, $t6, 1
	addiu	$t7, $t7, -1
	bne	$zero, $t7, copy
	nop
	sb	$zero, 0($t6)
copy_done:

	/* scan for "P2PT_ALL" */
	move	$t1, $a0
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

	lw	$t5, 0($t8)
	addiu	$t5, $t5, 1
	sw	$t5, 0($t8)
	move	$a0, $t0
	b	call_orig
	nop

find_next:
	addiu	$t1, $t1, 1
	b	find
	nop

call_orig:
	jr	$t9
	nop

	.globl	tramp_end
tramp_end:
