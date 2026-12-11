#ifndef LBA_DIAG_HW_H
#define LBA_DIAG_HW_H
/* Newly authored synthetic hardware diagnostics; no game engine or assets. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed short s16;
typedef signed int s32;
_Static_assert(sizeof(u32)==4 && sizeof(u16)==2,"wire widths");
#define B(a) (*(volatile u8 *)(a))
#define H(a) (*(volatile u16 *)(a))
#define L(a) (*(volatile u32 *)(a))
#define FENCE() __asm__ volatile("" ::: "memory")
#define SPINS 4000000u
#define SIGNATURE 0x4c424131u
#define CANARY 0xa53c96e1u
#define PAYLOAD_BYTES 2048u
#define TEST_LBA 32u
#define SHCOMM ((volatile u16 *)0x20004020)
#define MDCOMM ((volatile u16 *)0xa15120)
#define SUBCMD ((volatile u16 *)0xff8010)
#define SUBSTAT ((volatile u16 *)0xff8020)
#define CDCMD ((volatile u16 *)0xa12010)
#define CDSTAT ((volatile u16 *)0xa12020)
enum {OK=0,E_BOOT=0xe001,E_MASTER,E_SLAVE,E_TIMEOUT,E_CRC,E_ALIGN,E_BOUNDS,
 E_OWNER,E_SEQUENCE,E_STACK,E_NO_CD=0xe100,E_BIOS,E_UPLOAD,E_DRIVE,E_READ,E_HEADER,
 E_UNSUPPORTED=0xe200};
enum {SH_RENDER=1,SH_ROM_COPY,SH_DUAL_ROM,SH_ROM_CONTEND,SH_FIFO,SH_DMA,SH_MEMORY};
enum {CD_PING=1,CD_PROGRAM_WORD,CD_READ,CD_DRIVE};
/* Each CPU writes only its designated result/heartbeat; access through alias
 * 0x260... avoids cache incoherence. No address pointers cross this interface. */
struct shared {
 u32 signature,master_beat,slave_beat;
 u32 slave_seq,slave_done,slave_op,slave_crc,slave_ticks;
 u32 master_ticks,master_busy,slave_busy,render_frames,render_ticks,error;
 u32 dma_sar,dma_dar,dma_tcr,dma_chcr,dma_or;
 u32 clock_total,clock_last,waiting_ticks,work_ticks;
};
#define SHARED ((volatile struct shared *)0x26028000)
struct telemetry {
 u32 magic,frames,error,stage,menu,runs,crc,ticks,bytes,main_beat;
 u32 master_beat,slave_beat,sub_beat,cd_ready,sh_ticks,sub_ticks;
 u32 expected,latency,occupancy,seq,owner,flags;
};
#define TELEMETRY ((volatile struct telemetry *)0xff0400)
static inline u32 pattern(u32 i) {return 0x6d2b79f5u^(i*0x10201u);}
static inline u32 crc_byte(u32 crc,u8 b) {
 crc^=b;for(u16 i=0;i<8;i++)crc=(crc>>1)^((0u-(crc&1))&0xedb88320u);return crc;
}
static inline u32 crc_bytes(const volatile u8 *p,u32 n) {
 u32 c=~0u;while(n--)c=crc_byte(c,*p++);return ~c;
}
#endif
