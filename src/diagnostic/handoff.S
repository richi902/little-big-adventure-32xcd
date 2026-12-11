.text
.global handoff
handoff:
 jmp begin
 jmp fault
 jmp irq
 jmp irq
begin:
 move.w #0x2700,%sr
 move.l #0xfff000,%sp
 move.b #0,0xa15107
 lea 0x881000,%a0
 lea 0xff1000,%a1
 move.l #MAIN_BYTES,%d0
0: move.b (%a0)+,(%a1)+
 subq.l #1,%d0
 bne 0b
 jmp 0xff1000
fault:
 move.l #0xe001,0xff0408
1: bra 1b
irq: rte
