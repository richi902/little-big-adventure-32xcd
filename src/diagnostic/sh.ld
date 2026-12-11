OUTPUT_ARCH(sh)
ENTRY(master_start)
SECTIONS {
 .text 0x06000000 : AT(0) { *(.vectors) *(.start) *(.text*) *(.rodata*) . = ALIGN(4); }
 .data : { *(.data*) }
 .bss (NOLOAD) : { *(.bss*) *(COMMON) }
 /DISCARD/ : { *(.comment) *(.eh_frame*) }
 ASSERT(SIZEOF(.text) <= 0x10000,"SH code overlaps transfer arenas")
 ASSERT(SIZEOF(.data) == 0 && SIZEOF(.bss) == 0,"SH writable state must be explicit uncached arena")
 ASSERT(SIZEOF(.text)+0x10000+0x1000+0x2000 <= 196608,"Combined SH 192 KiB planning cap")
 /* transfer arenas 10000..20000, control 28000..29000; stacks 2a000..2c000 */
}
