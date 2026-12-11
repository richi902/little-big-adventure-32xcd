#include "hw.h"
#define S SHARED
#define FB ((volatile u16 *)0x24000000)
static u16 timer(void) {u16 h=B(0xfffffe12);return (h<<8)|B(0xfffffe13);}
static u32 master_clock(void) {
 u16 raw=timer();S->clock_total+=(u16)(raw-S->clock_last);S->clock_last=raw;return S->clock_total;
}
static void fail(u16 e) {S->error=e;SHCOMM[5]=e;for(;;)FENCE();}
static u32 rom_job(u32 role,u32 copy) {
 const volatile u32 *r=(const volatile u32 *)0x22030000;
 volatile u32 *d=(volatile u32 *)(0x26010000+role*0x4000);
 if(copy)for(u32 i=0;i<PAYLOAD_BYTES/4;i++)d[i]=r[i];
 return crc_bytes((const volatile u8 *)(copy?(u32)d:(u32)r),PAYLOAD_BYTES);
}
static u16 bg(u32 x,u32 y) {return 1+((x/16+y/16)%6);}
static void span(u32 y,u32 x0,u32 x1,u16 c) {
 /* Full words avoid the 32X framebuffer's byte-write transparency semantics. */
 for(u32 x=x0&~1u;x<x1;x+=2)FB[256+y*160+x/2]=(c<<8)|c;
}
static void background(void) {
 for(u32 y=0;y<224;y++){master_clock();for(u32 x=0;x<320;x+=2)FB[256+y*160+x/2]=(x>=256&&y>=48&&y<176)?(bg(x,y)<<8)|bg(x+1,y):0;}
}
static void render(u32 f) {
 /* Rebuild only old/new object bounds per physical bank after initial fill.
  * Position f-2 is the previous image in this draw bank. */
 if(f<2)background();
 u32 old=256+((f>=2?f-2:0)*2)%32,now=256+(f*2)%32;
 for(u32 y=48;y<80;y++)for(u32 x=old;x<old+32;x+=2)
  FB[256+y*160+x/2]=(bg(x,y)<<8)|bg(x+1,y);
 for(u32 y=48;y<80;y++)span(y,now,now+32,7);
 /* Flat shaded triangle scanline rasterization, deterministic synthetic input. */
 for(u32 y=112;y<176;y++)span(y,288-(y-112)/2,288+(y-112)/2,8);
 for(u32 y=0;y<256;y++)FB[y]=256+(y<224?y:223)*160;
 u32 wait_begin=master_clock();u32 n=SPINS;while(!(H(0x2000410a)&0x8000)){master_clock();if(!--n)fail(E_TIMEOUT);}
 H(0x20004100)=0x81;
 u16 bank=(H(0x2000410a)^1)&1;H(0x2000410a)=bank;
 n=SPINS;while((H(0x2000410a)&1)!=bank){master_clock();if(!--n)fail(E_TIMEOUT);}
 S->waiting_ticks+=master_clock()-wait_begin;
}
static u32 fifo(void) {
 /* External DREQ0, fixed 16-bit FIFO source, incrementing SDRAM destination.
  * 0x4401 = DM=01, SM=00, TS=01, AR=0, DE=1; DRCR0 selects external pin. */
 L(0xffffff8c)&=~1u;B(0xffffff71)=0;
 L(0xffffff80)=0x20004012;L(0xffffff84)=0x06010000;
 L(0xffffff88)=PAYLOAD_BYTES/2;L(0xffffff8c)=0x4400;
 L(0xffffffb0)=1;L(0xffffff8c)=0x4401;
 u32 wait_begin=master_clock();u32 n=SPINS;while(!(L(0xffffff8c)&2)){master_clock();if(!--n)break;}
 S->waiting_ticks+=master_clock()-wait_begin;
 S->dma_sar=L(0xffffff80);S->dma_dar=L(0xffffff84);S->dma_tcr=L(0xffffff88);
 S->dma_chcr=L(0xffffff8c);S->dma_or=L(0xffffffb0);
 L(0xffffff8c)&=~1u;
 if(!n||S->dma_tcr||S->dma_or&6)fail(E_TIMEOUT);
 return crc_bytes((volatile u8 *)0x26010000,PAYLOAD_BYTES);
}
static u32 dma(void) {
 /* DMAC channel 0: memory-to-memory, auto-request, 32-bit, increment src/dst.
  * CHCR TS=10, SM=01, DM=01, AR=1, DE=1. FIFO external DREQ remains PIO. */
 H(0x20004006)=0;
 L(0xffffff8c)&=~1u;
 L(0xffffff80)=0x02030000;L(0xffffff84)=0x06010000;L(0xffffff88)=PAYLOAD_BYTES/4;
 L(0xffffff8c)=0x5a00;L(0xffffffb0)=1;L(0xffffff8c)=0x5a01;
 u32 wait_begin=master_clock();u32 n=SPINS;while(!(L(0xffffff8c)&2)){master_clock();if(!--n)break;}
 S->waiting_ticks+=master_clock()-wait_begin;
 S->dma_sar=L(0xffffff80);S->dma_dar=L(0xffffff84);S->dma_tcr=L(0xffffff88);
 S->dma_chcr=L(0xffffff8c);S->dma_or=L(0xffffffb0);
 L(0xffffff8c)&=~1u;
 if(!n||S->dma_tcr||S->dma_or&6)fail(E_TIMEOUT);
 return crc_bytes((volatile u8 *)0x26010000,PAYLOAD_BYTES);
}
void sh_main(u32 role) {
 B(0xfffffe16)=0;
 if(role) {
  L(0x2602b000)=CANARY;
  while(S->signature!=SIGNATURE)FENCE();
  u32 last=0;
  for(;;) {
   if(L(0x2602b000)!=CANARY)fail(E_STACK);
   ++S->slave_beat;
   if(S->slave_seq==last)continue;
   u32 op=S->slave_op;u16 t=timer();
   S->slave_crc=rom_job(1,op==SH_ROM_COPY);
   S->slave_ticks=(u16)(timer()-t);S->slave_busy+=S->slave_ticks;
   FENCE();last=S->slave_seq;S->slave_done=last;
  }
 }
 volatile u32 *p=(volatile u32 *)S;for(u32 i=0;i<sizeof(*S)/4;i++)p[i]=0;
 L(0x2602a000)=CANARY;S->signature=SIGNATURE;B(0x20004000)=0x80;
 H(0x20004100)=0;
 for(u32 i=0;i<256;i++)H(0x20004200+2*i)=i?((i*3)&31)|(((i*5)&31)<<5)|(((i*7)&31)<<10):0x8000;
 SHCOMM[5]=0;SHCOMM[4]=0x7001;
 u16 previous=0;u32 f=0,job=0;
 for(;;) {
  if(L(0x2602a000)!=CANARY)fail(E_STACK);
  ++S->master_beat;master_clock();
  u16 seq=SHCOMM[1];if(seq==previous)continue;
  u16 op=SHCOMM[2];u32 begin=master_clock(),result=0;
  if(op<8)S->waiting_ticks=0;
  if(op==SH_RENDER){u16 t=timer();render(f++);S->render_ticks=(u16)(timer()-t);S->render_frames=f;}
  else if(op==SH_ROM_COPY||op==SH_DUAL_ROM||op==SH_ROM_CONTEND) {
   if(op!=SH_ROM_COPY){S->slave_op=op;FENCE();S->slave_seq=++job;}
   result=rom_job(0,op==SH_ROM_COPY);
   if(op!=SH_ROM_COPY){u32 w=master_clock(),n=SPINS;while(S->slave_done!=job){master_clock();if(!--n)fail(E_SLAVE);}S->waiting_ticks+=master_clock()-w;if(result!=S->slave_crc)fail(E_CRC);}
  }else if(op==SH_FIFO)result=fifo();
  else if(op==SH_DMA)result=dma();
  else if(op==SH_MEMORY) {
   volatile u32 *m=(volatile u32 *)0x26010000;
   for(u32 i=0;i<8192;i++)m[i]=pattern(i);
   for(u32 i=0;i<8192;i++)if(m[i]!=pattern(i))fail(E_CRC);
   result=crc_bytes((volatile u8 *)m,32768);
  }else if(op==8)result=((S->master_beat&65535)<<16)|(S->slave_beat&65535);
  else if(op==9)result=SHCOMM[3]==1?S->work_ticks:SHCOMM[3]==2?S->render_ticks:S->master_ticks;
  else fail(E_BOUNDS);
  if(op<8){S->master_ticks=master_clock()-begin;S->work_ticks=S->master_ticks-S->waiting_ticks;S->master_busy+=S->work_ticks;}
  SHCOMM[6]=result>>16;SHCOMM[7]=result;FENCE();SHCOMM[4]=seq;previous=seq;
 }
}
