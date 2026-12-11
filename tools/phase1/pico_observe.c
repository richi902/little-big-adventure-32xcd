/* External emulator observation only; never linked into target images. */
#include "pico/pico_int.h"
#include "pico/memory.h"
unsigned diag_word(unsigned region,unsigned offset) {
 unsigned char *p=0;
 if(region==0)p=PicoMem.ram;
 if(region==1&&Pico32xMem)p=Pico32xMem->sdram;
 if(region==2&&Pico_mcd)p=Pico_mcd->prg_ram;
 if(region==3&&Pico_mcd)p=Pico_mcd->word_ram2M;
 if(region>=4&&region<=5&&Pico32xMem)p=(void *)Pico32xMem->dram[region-4];
 return p?((unsigned short *)(p+offset))[0]:0;
}
unsigned diag_pc(unsigned i){return i==0?SekPc:i==1?msh2.pc:i==2?ssh2.pc:SekPcS68k;}
unsigned diag_flags(void){return PicoIn.AHW;}
unsigned diag_reg(unsigned i){return Pico32x.regs[i];}
unsigned diag_vdp(unsigned i){return Pico32x.vdp_regs[i];}
void diag_log(int level,const char *fmt,...){(void)level;(void)fmt;}

unsigned diag_bus(unsigned a){return m68k_read16(a);}
unsigned diag_cdreg(unsigned a){return Pico_mcd?*(unsigned short *)(Pico_mcd->s68k_regs+a):0;}
unsigned diag_shstate(unsigned cpu,unsigned field){SH2 *s=cpu?&ssh2:&msh2;return field==0?s->sr:field==1?s->vbr:field==2?s->pending_level:Pico32x.sh2irqi[cpu];}
unsigned diag_mainreg(unsigned i){return i<16?SekDar(i):SekSr;}
