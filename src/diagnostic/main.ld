OUTPUT_ARCH(m68k)
ENTRY(start)
SECTIONS {
 .text 0xff1000 : AT(0) { *(.start) *(.text*) *(.rodata*) . = ALIGN(4); }
 .data : { *(.data*) }
 .bss 0xff9000 (NOLOAD) : { __bss_start = .; *(.bss*) *(COMMON) . = ALIGN(4); __bss_end = .; }
 /DISCARD/ : { *(.comment) *(.eh_frame*) }
 ASSERT(SIZEOF(.text) <= 0x8000,"Main code exceeds resident window")
 ASSERT(SIZEOF(.data) == 0,"Main data requires explicit initialization")
 ASSERT(__bss_end <= 0xffb000,"Main state exceeds diagnostic arena")
 ASSERT(SIZEOF(.text)+SIZEOF(.bss)+0x1000+0x2000+0x800 <= 49152,"Main 48 KiB planning cap")
 /* 0xffb000 scratch, 0xffd000..fff000 stack, top 4KiB outside planned use */
}
