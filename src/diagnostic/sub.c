#include "hw.h"
static u32 drive_ready;
/* BIOS calls are interrupt serviced by the resident system BIOS. No BIOS bytes
 * are linked. The module runs above 0x6000; BIOS owns the lower area/stack. */
static u32 bios(u16 id,const void *p,void *q,u8 *carry) {
 register u32 d0 __asm__("d0")=id;
 register const void *a0 __asm__("a0")=p;
 register void *a1 __asm__("a1")=q;u8 c;
 __asm__ volatile("jsr 0x5f22.w\n scs %3":"+d"(d0),"+a"(a0),"+a"(a1),"=d"(c)::"cc","d1","memory");
 *carry=c;return d0;
}
static void stop_cdc(void){u8 c;bios(0x89,0,0,&c);}
static u16 drive(void) {
 u8 c;const u16 tracks[]={0x100,0xff00};
 stop_cdc();bios(0x10,tracks,0,&c);
 if(c)return E_DRIVE;
 drive_ready=1;return OK;
}
static u16 sector(u32 lba) {
 if(!drive_ready){u16 e=drive();if(e)return e;}
 u32 request[2]={lba,1};u8 c;u16 error=E_READ;
 stop_cdc();B(0xff8004)=3;bios(0x20,request,0,&c); /* ROMREADN */
 u16 previous=H(0xff800c);u32 wall=0,spins=0;
 while(wall<5*32552u&&++spins<SPINS) {
  u16 now=H(0xff800c);wall+=(now-previous)&4095;previous=now;
  bios(0x8a,0,0,&c);if(c)continue; /* CDCSTAT */
  u32 header=bios(0x8b,0,0,&c);if(c)continue; /* CDCREAD */
  u32 absolute=lba+150,sec=absolute/75,frame=absolute%75;
  u32 expected=(((sec/60)/10)<<28)|(((sec/60)%10)<<24)|(((sec%60)/10)<<20)|(((sec%60)%10)<<16)|((frame/10)<<12)|((frame%10)<<8)|1;
  if((u16)header!=(u16)expected){error=E_HEADER;break;}
  u32 n=SPINS;while(!(B(0xff8004)&0x40))if(!--n)break;
  if(!n){error=E_TIMEOUT;break;}
  u32 got=0;bios(0x8c,(void *)0x81000,&got,&c); /* CDCTRN */
  u8 ack;bios(0x8d,0,0,&ack); /* CDCACK */
  if(!c&&got==expected)error=OK;
  break;
 }
 stop_cdc();if(error)drive_ready=0;return error;
}
void sub_init(void) {
 drive_ready=0;
 B(0xff8003)=1; /* 2M, RET Main */
 for(u16 i=0;i<8;i++)SUBSTAT[i]=0;
 SUBSTAT[1]=0x0101;SUBSTAT[0]=0x5244;
}
void sub_main(void) {
 u16 last=0;
 for(;;) {
  ++SUBSTAT[6];u16 seq=SUBCMD[0];if(seq==last)continue;
  u16 op=SUBCMD[1],e=OK,begin=H(0xff800c);u32 crc=0;
  if(op==CD_DRIVE)e=drive();
  else if(op==CD_PROGRAM_WORD||op==CD_READ) {
   u32 n=SPINS;while((B(0xff8003)&7)!=2)if(!--n)break;
   if(!n)e=E_OWNER;
   else {
    if(op==CD_PROGRAM_WORD) {
     volatile u32 *pr=(volatile u32 *)0x20000,*wr=(volatile u32 *)0x81000;
     for(u32 i=0;i<PAYLOAD_BYTES/4;i++)pr[i]=pattern(i);
     for(u32 i=0;i<PAYLOAD_BYTES/4;i++)wr[i]=pr[i];
    }else e=sector(SUBCMD[2]);
    if(!e)crc=crc_bytes((volatile u8 *)0x81000,PAYLOAD_BYTES);
    /* Stop CDC on every exit before returning ownership. */
    stop_cdc();B(0xff8003)=1;
   }
  }else if(op!=CD_PING)e=E_BOUNDS;
  SUBSTAT[1]=e;SUBSTAT[2]=crc>>16;SUBSTAT[3]=crc;
  SUBSTAT[4]=(H(0xff800c)-begin)&4095;
  FENCE();SUBSTAT[0]=seq;last=seq;
 }
}
