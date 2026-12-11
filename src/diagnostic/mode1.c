/* BIOS discovery/reset protocol adapted from Devon Artmeier's Mode 1 library,
 * commit 74aa087ab25d2011853edd906fbda34161e48306 (ISC).
 * Copyright (c) 2024-2026 Devon Artmeier
 * Permission to use, copy, modify, and/or distribute this software for any
 * purpose with or without fee is hereby granted.
 * THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
 * WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
 * MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
 * ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
 * WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
 * ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
 * OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.
 * Changes: C implementation, bounded decompression and waits, readback,
 * resident caller; only three Sega BIOS stream locations supported initially.
 */
#include "hw.h"
#include "sub-image.h"
extern void diagnostic_pump(void);
struct kos {const volatile u8 *p,*end;u16 bits,count;u8 error;};
static u8 byte(struct kos *s){if(s->p==s->end){s->error=1;return 0;}return *s->p++;}
static void descriptor(struct kos *s){u16 a=byte(s);s->bits=a|((u16)byte(s)<<8);s->count=16;}
static u16 bit(struct kos *s) {
 u16 b=s->bits&1;s->bits>>=1;
 /* Kosinski prefetches the next descriptor before the token payload. */
 if(!--s->count)descriptor(s);return b;
}
static int expand(u32 source) {
 struct kos s={(const volatile u8 *)source,(const volatile u8 *)0x420000,0,0,0};
 volatile u8 *d=(volatile u8 *)0x420000;u32 out=0,steps=0;descriptor(&s);
 while(!s.error&&++steps<65536) {
  if(bit(&s)){if(out>=0x6000)return 0;d[out++]=byte(&s);continue;}
  s32 back;u32 len;
  if(!bit(&s)){u32 a=bit(&s);len=(a<<1)|bit(&s);len+=2;back=(s32)byte(&s)-256;}
  else {
   u32 lo=byte(&s),hi=byte(&s);back=(s32)(((hi&0xf8)<<5)|lo)-8192;len=hi&7;
   if(!len){len=byte(&s);if(!len)return !s.error&&out>=0x100;if(len==1)continue;len++;}
   else len+=2;
  }
  if(back>=0||(u32)(-back)>out||len>0x6000-out)return 0;
  while(len--){d[out]=d[out+back];out++;}
 }
 return 0;
}
static int wait_control(u8 mask,u8 value) {
 for(u32 n=0;n<SPINS;n++)if((B(0xa12001)&mask)==value)return 1;return 0;
}
int mode1_boot(void) {
 if(L(0x400100)!=0x53454741||H(0x400180)!=0x4252)return E_NO_CD;
 const u32 candidates[]={0x415800,0x416000,0x41ad00};u32 stream=0;
 for(u32 i=0;i<3;i++)if(B(candidates[i]+0x6d)=='S'&&B(candidates[i]+0x6e)=='E'&&B(candidates[i]+0x6f)=='G'&&B(candidates[i]+0x70)=='A'){stream=candidates[i];break;}
 if(!stream)return E_BIOS;
 H(0xa12002)=0xff00;B(0xa12001)=3;B(0xa12001)=2;B(0xa12001)=0;
 for(volatile u16 i=0;i<256;i++)FENCE();
 B(0xa12001)=2;if(!wait_control(3,2))return E_UPLOAD;
 /* Clear every Program RAM bank while Sub is reset/halted. Firmware working
  * variables outside the compressed BIOS must not inherit power-on garbage. */
 for(u16 bank=0;bank<4;bank++) {
  H(0xa12002)=(bank<<6)|2;
  for(u32 i=0;i<0x10000;i++){H(0x420000+2*i)=0;if(!(i&255))diagnostic_pump();}
 }
 H(0xa12002)=2;
 if(!expand(stream))return E_BIOS;
 for(u32 i=0;i<SUB_BYTES;i++)B(0x426000+i)=sub_image[i];
 if(crc_bytes((volatile u8 *)0x426000,SUB_BYTES)!=SUB_CRC)return E_UPLOAD;
 for(u16 i=0;i<8;i++)CDCMD[i]=0;
 B(0xa12002)=0x2a;B(0xa12001)=1;
 if(!wait_control(3,1))return E_UPLOAD;
 return OK;
}
