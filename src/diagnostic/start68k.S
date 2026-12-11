.section .start,"ax"
.global start,exception,irq
start:
 move.w #0x2700,%sr
 move.l #0xfff000,%sp
 move.w #0x100,0xa11100
 move.w #0,0xa11200
 lea __bss_start,%a0
 lea __bss_end,%a1
0: cmpa.l %a0,%a1
 beq 1f
 clr.l (%a0)+
 bra 0b
1: jsr main
exception:
 move.l #0xe001,0xff0408
2: bra 2b
irq: rte
