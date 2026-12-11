.section .module,"ax"
.global module
module:
 .asciz "MAIN-SUBCPU"
 .word 1,0
 .long 0,0
 .long entries-module
 .long 0
entries:
 .word init-entries,run-entries,int2-entries,null-entries,0
init:
 movem.l %d0-%d7/%a0-%a6,-(%sp)
 lea __bss_start,%a0
 lea __bss_end,%a1
0: cmpa.l %a0,%a1
 beq 1f
 clr.l (%a0)+
 bra 0b
1: jsr sub_init
 movem.l (%sp)+,%d0-%d7/%a0-%a6
 rts
run: jmp sub_main
int2: addq.w #1,0xff802e
null: rts
