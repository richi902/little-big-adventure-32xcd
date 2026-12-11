# Phase 1 hardware test guide

No physical hardware result is claimed. Use the synthetic local outputs from the exact committed source/build manifest. Do not copy game assets or a BIOS onto the diagnostic disc. The cartridge requires an external qualified platform security block; its redistribution status is unresolved. The corresponding Mega-CD BIOS is used from your attached hardware, never linked into the ROM.

Build from the repository root:

```sh
make test
make phase1 BOOT_BLOCK='/path/to/private/qualified/boot-block-or-reference.s'
make phase1-memory
make phase1-catalog
```

The known local boot input is `../everdrive-v1-ram-diagnostic/references/32xHomebrew/32xhelloworld/m68k_crt1.s`; the builder checks the extracted block against `tools/phase1/inputs.lock.json`. Pass `M68K_PREFIX` and `SH_PREFIX` to select qualified native toolchains. See the Phase 1 report for versions and source-build limits.

Outputs are `build/phase1/lba-phase1-diagnostic.32x`, `build/phase1/lba-phase1-data.bin` and `build/phase1/lba-phase1-data.cue`. Copy the cartridge to the EverDrive using its normal menu. Burn/mount the CUE as a **raw MODE1/2352** track, preserving its BIN filename; this is a four-second synthetic data disc, not a CD-boot game. A non-bootable disc is intentional: start from cartridge. The data sector at LBA 32 contains the same deterministic 2 KiB pattern as the ROM, CRC32 **38F0A7CE**. No external RAM option is enabled.

Start with the no-expansion profile and leave the Mega-CD uninitialized. Check system status, then CPU heartbeats; both SH-2 counters and Main must advance. Up/Down selects tests, A runs the selected test, C selects the next, B clears the error/stops soak between batches. Start toggles repeated soak batches. Six-button pads are polled once per display frame. Values on TV are hexadecimal. `FFFFFFFF` means unavailable. A failed transfer remains on the resident menu; photograph it before retrying. The small synthetic viewport occupies the rightmost 64 columns so the MD diagnostic text remains readable.

Perform these in order, first on PAL and then on a separately identified NTSC stack:

1. Cold boot and warm reset the cartridge. Record region, Main/Master/Slave heartbeat progress. Verify the resident menu without a disc or working Sub. Run memory integrity, ROM bandwidth, dual-SH-2 ROM access, arbitration, FIFO-to-SDRAM and SH-2 DMA. Memory integrity writes only the designated SDRAM test arena, not live code or stacks.
2. Run framebuffer test. Look for an indexed checker background, a moving square and a flat triangle at the right edge, clean old-object restoration and stable bank flips. Menu text must remain readable. The viewport is deliberately small; this is no LBA renderer or full-screen performance proof.
3. Run Sub Program to Word, then Word to Main. This initializes Mode 1 only after the standalone 32X baseline. Confirm Sub heartbeat and `WORD OWNER=1` after completion. Main uploads the BIOS/module only while the Sub is reset/halted and verifies the module CRC. A success is the stable **2M** baseline; no 1M banking test is enabled.
4. Insert the supplied synthetic disc. Run CD read and end-to-end transfer. Require CRC `38F0A7CE`, bytes `00000800`, error zero, returned Word ownership and continued Main/Master/Slave/Sub counters. Repeat reads before/during/after ROM tests.
5. Run concurrent workload: the Sub reads CD while Master renders and Slave continues its independent loop, then Main bridges the verified Word RAM payload through FIFO/DMA to SDRAM. Compare frame/transfer counters with the isolated tests. Slave rendering/raster offload is not implemented.
6. Eject the disc, run CD read and require a bounded `E104` read failure or a documented BIOS/drive error, with the resident menu and SH-2s alive. Reinsert and retry the same test. A stuck BIOS call is bounded by the Main supervisor; the following retry resets/reloads the Sub, without stealing active Word RAM. Test a damaged/wrong synthetic disc and require CRC/header/read error, then retry with the correct disc. Do not remove the cartridge while powered.
7. Run Start soak for at least 30 minutes per physical stack, including the above CD error/retry cycles. Hold B or Start until a bounded batch finishes to stop. With CD already initialized each batch includes a CD read and bridge; otherwise it is an SH-2/ROM/render baseline. Record the run count before/after, all error/owner fields and visible corruption. Test power-on versus reset, optical media versus ODE separately.

Record commit SHA, `build.json` output hashes, toolchain identities, console/32X/Mega-CD models, EverDrive/firmware, BIOS identity/region, video clock, disc/burner/ODE, reset method, selected test, bytes, CRC/expected CRC, latency frames, FRT counts, Sub timer, error/stage/sequence and photographs/capture. Keep raw counters; do not infer missing timer values. SH-2 timing is in clock/8 ticks, with nominal PAL/NTSC clocks explicitly distinguished. The Sub stopwatch field is modulo 4096 and **cannot by itself measure a whole seek**. Main frame latency covers the whole request at one-refresh resolution.

Error families: `E001` boot/exception; `E002/E003` CPU startup/heartbeat; `E004` timeout; `E005` CRC; `E006/E007` alignment/bounds; `E008` ownership; `E009` sequence; `E00A` stack; `E100` absent Mega-CD; `E101` unsupported/decompression-failed BIOS; `E102` module upload; `E103` drive; `E104` read; `E105` sector header; `E200` unsupported feature. Current BIOS discovery supports Sega stream signatures at 0x15800, 0x16000 and 0x1AD00, not every BIOS variant.

Physical acceptance requires all paths on both PAL and NTSC, measured timer calibration, alignment matrices, long-run stability and explicit failure/retry evidence. Emulator success alone does not close those gates. Do not proceed to integrated gameplay on the strength of this diagnostic.
