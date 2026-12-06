/*
 * P2CN user-mode trampoline v3 - self-reporting (log the incoming paths).
 *
 * For the first 5 calls it appends the incoming path to the log, using the
 * saved original sceIoOpen stub and synthesized sceIoWrite / sceIoClose
 * syscall stubs.  PSP syscalls preserve all registers except v0, so the
 * pointers stay valid across the calls.
 *
 * Patched immediates (code offsets):
 *    0 hi/lo  cn_path      "ms0:/P2CN/P2PT_ALL.cpk"
 *    8 hi/lo  orig_open    saved original stub (jr ra; syscall N_open)
 *   16 hi/lo  log_path    "ms0:/P2CN/p2cn.log"
 *   24 hi/lo  write_stub  (jr ra; syscall N_write)
 *   32 hi/lo  close_stub  (jr ra; syscall N_close)
 *   40 hi/lo  fd_slot     scratch word
 *   48 hi/lo  cnt_slot    scratch word
 */

	.set	noreorder
	.set	noat

	.text
	.globl	tramp_start
tramp_start:
	lui	$t0, 0x0000
	ori	$t0, $t0, 0x0000	/* cn_path   */
	lui	$t9, 0x0000
	ori	$t9, $t9, 0x0000	/* orig_open */
	lui	$t4, 0x0000
	ori	$t4, $t4, 0x0000	/* log_path  */
	lui	$t6, 0x0000
	ori	$t6, $t6, 0x0000	/* write     */
	lui	$t7, 0x0000
	ori	$t7, $t7, 0x0000	/* close     */
	lui	$t8, 0x0000
	ori	$t8, $t8, 0x0000	/* fd_slot   */
	lui	$t5, 0x0000
	ori	$t5, $t5, 0x0000	/* cnt_slot  */

	addiu	$sp, $sp, -32
	sw	$ra, 28($sp)
	sw	$a0, 24($sp)
	sw	$a1, 20($sp)
	sw	$a2, 16($sp)

	/* count calls; report only the first 5 */
	lw	$t3, 0($t5)
	addiu	$t3, $t3, 1
	sw	$t3, 0($t5)
	li	$t2, 5
	sltu	$t2, $t2, $t3
	bnez	$t2, report_done
	nop

	/* fd = orig_open(log_path, O_WRONLY|O_CREAT|O_APPEND, 0777) */
	move	$a0, $t4
	li	$a1, 0x0601
	li	$a2, 0777
	jalr	$t9
	nop
	bltz	$v0, report_done
	nop
	sw	$v0, 0($t8)

	/* write(fd, path, 64) */
	move	$a0, $v0
	lw	$a1, 24($sp)
	li	$a2, 64
	jalr	$t6
	nop

	/* write(fd, "\r\n", 2) : the CRLF lives right after the log path */
	lw	$a0, 0($t8)
	li	$a1, 20
	addu	$a1, $t4, $a1
	li	$a2, 2
	jalr	$t6
	nop

	/* close(fd) */
	lw	$a0, 0($t8)
	jalr	$t7
	nop

report_done:
	lw	$ra, 28($sp)
	lw	$a0, 24($sp)
	lw	$a1, 20($sp)
	lw	$a2, 16($sp)
	addiu	$sp, $sp, 32

	/* scan a0 for "P2PT_ALL" */
	beq	$a0, $zero, call_orig
	nop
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
