#include "hw.h"
#include "font.h"
#include "resource_memory.h"
#define T TELEMETRY
#define VD H(0xc00000)
#define VC H(0xc00004)
extern int mode1_boot(void);
static u16 seq,cdseq,cd_present,cd_live,previous_pad,selection,last_blank,render_during_cd,soak;
static u32 refresh,run_count;
static const char *const menus[]={"SYSTEM STATUS","CPU HEARTBEATS","MEMORY INTEGRITY","ROM BANDWIDTH","CD READ TEST","END TO END TRANSFER","FRAMEBUFFER TEST","CONCURRENT WORKLOAD","STABILITY SOAK","SUB PROGRAM TO WORD","WORD TO MAIN CPU","MAIN FIFO TO SDRAM","SH2 DMA ROM TO SDRAM","DUAL SH2 ROM ACCESS","ROM BUS ARBITRATION"};
static void reg(u16 r,u16 v){VC=0x8000|(r<<8)|v;}
static void addr(u16 a){L(0xc00004)=0x40000000u|((a&0x3fff)<<16)|(a>>14);}
static void text(u16 x,u16 y,const char *s){addr(0xc000+2*(y*64+x));while(*s&&x++<40)VD=0x8000+(u8)*s++;}
static void hex(u16 x,u16 y,u32 v){char b[9];for(u16 i=0;i<8;i++)b[i]="0123456789ABCDEF"[(v>>(28-4*i))&15];b[8]=0;text(x,y,b);}
static void ui(void) {
 reg(1,4);reg(0,4);reg(2,0x30);reg(3,0x3c);reg(4,7);reg(5,0x7a);
 reg(7,0);reg(10,255);reg(11,0);reg(12,0x81);reg(13,0x3f);reg(15,2);reg(16,1);reg(17,0);reg(18,0);
 addr(0);for(u32 i=0;i<32768;i++)VD=0;
 addr(0);for(u16 c=0;c<128;c++)for(u16 y=0;y<8;y++){
  u32 row=0;for(u16 x=0;x<5;x++)if(font[c][y]&(16>>x))row|=0xf0000000u>>(4*x);
  VD=row>>16;VD=row;
 }
 L(0xc00004)=0xc0000000;for(u16 i=0;i<64;i++)VD=i?0xeee:0;
 reg(1,0x44);
 text(0,0,"LBA PHASE 1 / SYNTHETIC DIAGNOSTICS");
 text(0,2,"CARTRIDGE BOOT / EXTERNAL RAM OFF");
}
static void pump(void) {
 u16 blank=(VC>>3)&1;
 if(blank&&!last_blank){++T->frames;++T->main_beat;if(cd_present)B(0xa12000)|=1;}
 last_blank=blank;
}
void diagnostic_pump(void){pump();}
static u16 vblank(void) {
 u16 status=VC;u8 result;
 __asm__ volatile("btst #3,%1\n sne %0":"=d"(result):"d"(status):"cc");
 return result;
}
static int frame(void) {
 u32 n=SPINS;while(vblank()){pump();if(!--n)return 0;}
 n=SPINS;while(!vblank()){pump();if(!--n)return 0;}
 pump();return 1;
}
static u16 pad(void){
 B(0xa10009)=0x40;B(0xa10003)=0x40;__asm__ volatile("nop\n nop");
 u16 hi=B(0xa10003);B(0xa10003)=0;__asm__ volatile("nop\n nop");u16 lo=B(0xa10003);B(0xa10003)=0x40;
 return (~hi&63)|((~lo&0x30)<<2);
}
static void show(void) {
 text(0,3,"                                        ");text(0,3,menus[selection]);
 text(0,4,"UP DOWN SELECT  A RUN  B CLEAR  C NEXT");
 text(0,5,"START SOAK / ALL VALUES HEX");
 text(0,7,"ERROR       CRC32       EXPECTED");hex(0,8,T->error);hex(12,8,T->crc);hex(24,8,T->expected);
 text(0,10,"BYTES       LATENCY FR  SH FRT");hex(0,11,T->bytes);hex(12,11,T->latency);hex(24,11,T->sh_ticks);
 text(0,13,"RUNS        SUB TIMER   MAIN HB");hex(0,14,T->runs);hex(12,14,T->sub_ticks);hex(24,14,T->main_beat);
 text(0,16,"MASTER      SLAVE       SUB HB");hex(0,17,T->master_beat);hex(12,17,T->slave_beat);hex(24,17,T->sub_beat);
 text(0,19,"CD STATE    WORD OWNER  STAGE");hex(0,20,T->cd_ready);hex(12,20,T->owner);hex(24,20,T->stage);
 text(0,22,"RATE B/S    BUSY PERCENT / FRT WINDOW");hex(0,23,T->ticks);hex(12,23,T->occupancy);
 text(0,26,"PAL/NTSC AUTO  320X224 INDEXED  2M RAM");
}
static u16 sh_start(u16 op,u16 arg) {
 MDCOMM[2]=op;MDCOMM[3]=arg;FENCE();MDCOMM[1]=++seq;T->seq=seq;return seq;
}
static u16 sh_finish(u32 *result) {
 u32 n=SPINS;while(MDCOMM[4]!=seq){if(MDCOMM[5]>=0xe000)return MDCOMM[5];pump();if(!--n)return E_TIMEOUT;}
 *result=((u32)MDCOMM[6]<<16)|MDCOMM[7];return OK;
}
static u16 sh(u16 op,u16 arg,u32 *result){sh_start(op,arg);return sh_finish(result);}
static void sample_render(void) {
 u32 ticks,work;if(!sh(9,0,&ticks)){T->sh_ticks=ticks;if(!sh(9,1,&work)&&ticks)T->occupancy=work*100/ticks;}
}
static u16 ensure_cd(void) {
 if(cd_live)return OK;
 T->stage=0x20;
 u16 e=mode1_boot();if(e){T->cd_ready=e;return e;}
 cd_present=1;
 for(u16 i=0;i<300;i++) {
  if(CDSTAT[0]==0x5244){cd_live=1;cdseq=0;T->cd_ready=1;T->stage=0x21;return OK;}
  if(!frame())return E_TIMEOUT;
 }
 T->cd_ready=E_TIMEOUT;return E_TIMEOUT;
}
static u16 cd(u16 op) {
 u16 e=ensure_cd();if(e)return e;
 if((B(0xa12003)&7)!=1)return E_OWNER;
 CDCMD[1]=op;CDCMD[2]=TEST_LBA;
 FENCE();CDCMD[0]=++cdseq;
 if(op==CD_PROGRAM_WORD||op==CD_READ)B(0xa12003)=2;
 for(u16 i=0;i<600;i++) {
  if(CDSTAT[0]==cdseq) {
   e=CDSTAT[1];T->sub_ticks=CDSTAT[4];T->sub_beat=CDSTAT[6];T->owner=B(0xa12003)&7;
   if((op==CD_PROGRAM_WORD||op==CD_READ)&&T->owner!=1)return E_OWNER;
   T->crc=((u32)CDSTAT[2]<<16)|CDSTAT[3];
   if(e){cd_live=0;T->cd_ready=e;}return e;
  }
  if(render_during_cd){u32 rendered;u16 re=sh(SH_RENDER,0,&rendered);if(re)return re;sample_render();}
  if(!frame())return E_TIMEOUT;
 }
 cd_live=0;T->cd_ready=E_TIMEOUT;return E_TIMEOUT;
}
static u16 bridge(const volatile u16 *source) {
 u32 result=0,n=SPINS;
 H(0xa15106)=0;H(0xa15110)=PAYLOAD_BYTES/2;H(0xa15106)=4;sh_start(SH_FIFO,0);
 for(u32 i=0;i<PAYLOAD_BYTES/2;i++) {
  while(H(0xa15106)&0x8000)if(!--n){H(0xa15106)=0;return E_TIMEOUT;}
  H(0xa15112)=source[i];
 }
 u16 e=sh_finish(&result);H(0xa15106)=0;T->crc=result;return e;
}
static int word_owned(void *context){(void)context;return (B(0xa12003)&7)==1;}
static u16 read_word_payload(void) {
 struct resource_window window={(volatile u8 *)0x600000,192*1024,word_owned,0};
 struct resource_backend backends[RES_STORES]={{0}};
 backends[RES_WORD]=(struct resource_backend){192*1024,1,1,resource_window_read,resource_window_write,&window};
 struct resource r={1,0x1000,PAYLOAD_BYTES,1,RES_WORD};
 int e=resource_read(&r,0,(void *)0xffb000,PAYLOAD_BYTES,1,backends);
 return e==RES_OK?OK:e==RES_OWNER?E_OWNER:E_BOUNDS;
}
static void heartbeats(void) {
 u32 v;if(!sh(8,0,&v)){T->master_beat=v>>16;T->slave_beat=v&65535;}
 if(cd_present)T->sub_beat=CDSTAT[6];
}
static u16 run(u16 test) {
 u32 result=0,begin=T->frames;u16 e=OK;T->stage=0x100+test;
 T->crc=0;T->sh_ticks=0;T->sub_ticks=0;T->bytes=0;T->expected=PATTERN_CRC;T->ticks=0xffffffffu;T->occupancy=0xffffffffu;
 if(test<2){heartbeats();return OK;}
 if(test==2)e=sh(SH_MEMORY,0,&result);
 else if(test==3||test>=12) {
  u16 op=test==12?SH_DMA:test==13?SH_DUAL_ROM:test==14?SH_ROM_CONTEND:SH_ROM_COPY;
  u32 main_rom_sum=PATTERN_CRC;sh_start(op,0);
  if(test==14){const volatile u8 *p=(volatile u8 *)0x8b0000;main_rom_sum=crc_bytes(p,PAYLOAD_BYTES);}
  e=sh_finish(&result);if(!e&&main_rom_sum!=PATTERN_CRC)e=E_CRC;T->bytes=PAYLOAD_BYTES;T->crc=result;
  if(!e){u32 ticks,work;sh(9,0,&ticks);T->sh_ticks=ticks;sh(9,1,&work);if(ticks)T->occupancy=work*100/ticks;}
 }
 else if(test==4||test==5||test==7||test==9||test==10) {
  render_during_cd=test==7;
  e=cd(test==9||test==10?CD_PROGRAM_WORD:CD_READ);render_during_cd=0;
  if(!e) {
   T->bytes=PAYLOAD_BYTES;result=crc_bytes((volatile u8 *)0x601000,PAYLOAD_BYTES);if(result!=T->crc)e=E_CRC;
   if(test==10){e=read_word_payload();result=crc_bytes((volatile u8 *)0xffb000,PAYLOAD_BYTES);}
   if(test==5||test==7)e=bridge((volatile u16 *)0x601000);
   else T->crc=result;
  }

 }
 else if(test==6){for(u16 i=0;i<120;i++){e=sh(SH_RENDER,0,&result);if(e)break;}sample_render();T->expected=0;}
 else if(test==11){e=bridge((volatile u16 *)0x8b0000);T->bytes=PAYLOAD_BYTES;}
 else if(test==8){ /* Bounded batch; caller can stop between batches. */
  for(u16 i=0;i<60;i++){e=sh(SH_ROM_COPY,0,&result);if(e||result!=PATTERN_CRC){e=e?e:E_CRC;break;}e=sh(SH_RENDER,0,&result);if(e)break;}
  T->expected=0;
  if(cd_live&&!e){render_during_cd=1;e=cd(CD_READ);render_during_cd=0;if(!e)e=bridge((volatile u16 *)0x601000);T->expected=PATTERN_CRC;T->bytes=PAYLOAD_BYTES;}
 }
 if(test==2){T->crc=result;T->expected=MEMORY_CRC;T->bytes=32768;}
 if(!e&&T->bytes&&T->crc!=T->expected)e=E_CRC;
 T->latency=T->frames-begin; /* Whole job frame time, includes waits. */
 if(T->sh_ticks&&test!=6&&test!=7)T->ticks=(u32)(((unsigned long long)T->bytes*((refresh==50?22801467u:23011360u)/8))/T->sh_ticks);
 ++T->runs;return e;
}
void main(void) {
 volatile u32 *p=(volatile u32 *)T;for(u32 i=0;i<sizeof(*T)/4;i++)p[i]=0;
 T->magic=SIGNATURE;L(0xffd000)=CANARY;ui();refresh=(B(0xa10001)&0x40)?50:60;
 T->flags=refresh;T->stage=1;show();
 /* Restart the SH boot ROMs explicitly on both cold and warm Main entry.
  * Main is resident; ADEN stays set. This avoids stale reset-ready tokens
  * being consumed/cleared by the platform security handoff. */
 B(0xa15101)&=~2u;
 for(volatile u16 delay=0;delay<256;delay++)FENCE();
 for(u16 i=0;i<8;i++)MDCOMM[i]=0;
 B(0xa15101)|=2;
 u32 n=SPINS;while(L(0xa15120)!=0x4d5f4f4b)if(!--n)break;
 if(!n){T->error=E_MASTER;goto menu;}
 n=SPINS;while(L(0xa15124)!=0x535f4f4b)if(!--n)break;
 if(!n){T->error=E_SLAVE;goto menu;}
 /* Both BIOS tokens observed before clearing any communication word. */
 MDCOMM[4]=0;MDCOMM[5]=0;L(0xa15120)=0;
 n=SPINS;while(MDCOMM[4]!=0x7001)if(!--n)break;
 if(!n){T->error=E_MASTER;goto menu;}
 MDCOMM[4]=0;L(0xa15124)=0;
 T->stage=2;
 for(u16 i=0;i<5;i++)frame();
 heartbeats();u32 mb=T->master_beat,sb=T->slave_beat;
 for(u16 i=0;i<5;i++)frame();heartbeats();
 if(T->master_beat==mb)T->error=E_MASTER;
 if(T->slave_beat==sb)T->error=E_SLAVE;
 T->stage=3;
menu:
 for(;;) {
  if(!frame()){T->error=E_TIMEOUT;show();continue;}
  u16 buttons=pad(),pressed=buttons&~previous_pad;previous_pad=buttons;
  if(pressed&1)selection=(selection+14)%15;
  if(pressed&2||pressed&0x20)selection=(selection+1)%15;
  if(pressed&0x10){T->error=0;soak=0;}
  if(pressed&0x80){soak^=1;selection=8;}
  if(pressed&0x40||soak){T->error=run(soak?8:selection);++run_count;if(T->error)soak=0;}
  T->menu=selection;
  if(L(0xffd000)!=CANARY)T->error=E_STACK;
  if(T->stage>=3&&(!T->error||(T->error>=E_NO_CD&&T->error<=E_HEADER)||(T->error==E_CRC&&cd_live))&&MDCOMM[5]<0xe000&&(T->frames%30==0))heartbeats();
  if(pressed||T->frames%30==0)show();
 }
}
