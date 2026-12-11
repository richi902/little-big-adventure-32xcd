/* BIOS supplies M_OK/S_OK, VBRs from cartridge header. No fake handshakes. */
.section .vectors,"a"
.macro vectors entry,stack,reset
 .long \entry,\stack,\entry,\stack
 .rept 60
 .long sh_fault
 .endr
 .rept 7
 .long sh_fault
 .endr
 .long \reset
.endm
vectors master_start,0x0602b000,master_reset
vectors slave_start,0x0602c000,slave_reset
.section .start,"ax"
.global master_start,slave_start
master_start:
 mov.l master_stack,r15
 mov.l mtoken,r1
 bra wait_release
 mov #0,r4
slave_start:
 mov.l slave_stack,r15
 mov.l stoken,r1
 mov #1,r4
wait_release:
 mov.l cache,r0
 mov #0x10,r2
 mov.b r2,@r0
 mov.l irq_clear,r2
 mov #0,r0
 .rept 5
 mov.w r0,@-r2
 .endr
 mov.l adapter,r2
 mov.b r0,@(1,r2)
 mov.l wait_count,r3
0: mov.l @r1,r0
 tst r0,r0
 bt 1f
 dt r3
 bf 0b
 bra sh_fault
 nop
1:
 mov #0x11,r2
 mov.l cache,r0
 mov.b r2,@r0
 mov #0x20,r0
 ldc r0,sr
 mov.l entry,r0
 jmp @r0
 nop
master_reset:
 mov.l vres_clear,r1
 mov.w r0,@r1
 mov.l mtoken,r1
 mov.l mok,r0
 mov.l r0,@r1
 bra master_start
 nop
slave_reset:
 mov.l vres_clear,r1
 mov.w r0,@r1
 mov.l stoken,r1
 mov.l sok,r0
 mov.l r0,@r1
 bra slave_start
 nop
sh_fault:
 mov.l error_port,r0
 mov.l error_code,r1
 mov.w r1,@r0
2: bra 2b
 nop
.align 2
master_stack: .long 0x0602b000
slave_stack: .long 0x0602c000
cache: .long 0xfffffe92
irq_clear: .long 0x2000401e
adapter: .long 0x20004000
mtoken: .long 0x20004020
stoken: .long 0x20004024
wait_count: .long 20000000
entry: .long _sh_main
error_port: .long 0x2000402a
error_code: .long 0xe001

.align 2
vres_clear: .long 0x20004014
mok: .long 0x4d5f4f4b
sok: .long 0x535f4f4b
