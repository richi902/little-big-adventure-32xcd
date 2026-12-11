OUTPUT_ARCH(m68k)
ENTRY(module)
SECTIONS {
 .text 0x6000 : AT(0) { *(.module) *(.text*) *(.rodata*) . = ALIGN(4); }
 .data : { *(.data*) }
 .bss 0x18000 (NOLOAD) : { __bss_start = .; *(.bss*) *(COMMON) . = ALIGN(4); __bss_end = .; }
 /DISCARD/ : { *(.comment) *(.eh_frame*) }
 ASSERT(SIZEOF(.text) <= 0xa000,"Sub BIOS module exceeds bank zero")
 ASSERT(SIZEOF(.data) == 0,"Sub data requires explicit initialization")
 ASSERT(__bss_end <= 0x20000,"Sub state overlaps pattern arena")
 ASSERT(0x6000+SIZEOF(.text)+SIZEOF(.bss)+0x2000+0x1000 <= 393216,"Sub 384 KiB cap incl BIOS/stack/scratch")
}
