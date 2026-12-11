# Phase 1 hybrid hardware foundation

Implementation date: 2026-12-11. **Synthetic diagnostic software delivered; physical Phase 1 acceptance is not complete.** No integrated gameplay or complete LBA renderer has been started. The feasibility gate remains not passed. All Phase 0B tools/tests, 119 scene rows, 1,071 validated section extents and resource metadata are retained.

The primary target remains cartridge boot with simultaneous 32X and Mega-CD Mode 1. Optional external cartridge RAM is now supported architecturally, disabled by default; the no-expansion diagnostic remains the initial baseline. No EverDrive register access is implemented and this work did not wait for the separate qualification project. The six simulated profiles are 0, 512 KiB, 1, 2, 4 and 7 MiB. The 7 MiB profile reserves **1 MiB boot/code plus 7 MiB writable data in 8 MiB total backing**, not 4 MiB immutable ROM plus 7 MiB RAM. See [external RAM](EXTERNAL_RAM_INTERFACE.md).

## Build and outputs

Build status: **PASS on native Apple Silicon**. Both CPU-family toolchains were built from source inside this project's ignored directory, without modifying neighboring projects. Main/Sub use GCC 14.2.0 `-m68000`; Master/Slave share one SDRAM image built with GCC 14.2.0 `-m2 -mb`, with separate entry points, vectors, stacks and heartbeats. GNU assembler/linker/binutils are 2.42. No hosted libc, SGDK or game engine is linked. The small C aggregate helpers are authored here; integer helpers come from libgcc.

The source rebuild pins binutils 2.42 (`f6e4d41fd5fc778b06b7891457b3620da5ecea1006c6a4a41ae998109f85a800`) and GCC 14.2.0 (`a7b39bc69cbf9e25826c5a60ab26477001f7c08d85cec04bc0e29cabed6f3cc9`). Host: Darwin arm64, Apple clang 21, Make 3.81, gmp 6.3.0, mpfr 4.2.2, libmpc 1.4.1. System zlib avoids bundled-zlib incompatibility with the current Apple SDK. SDK/system-library source reproduction is not hermetic. Exact compiler/binutils/libgcc binary hashes and configure arguments are in `tools/phase1/toolchain.lock.json` and local `build.json`.

The previously pinned Marsdev revision `3318d3f39823154b24ce48bfa5d8fe6e3f6cde3f` and both builder submodule pins are preserved in `tools/toolchain-candidates.json`. Its GCC 15.2.0 path was inspected, not built or substituted silently. The direct GNU build reuses proven local compiler infrastructure and verifies the actual native build instead. Crucially, libgcc must be built with the CPU flags too: a first build's default later-68000 helpers caused startup regressions despite `-m68000` application objects. Rebuilding with `-m68000 -msoft-float` fixed cold/reset boot; the builder also inspects selected linked arithmetic helpers for undecoded non-68000 instructions. SH-2 libgcc is built with `-m2 -mb`.

From the repository root:

```sh
SOURCE_CACHE=/path/to/gnu/archive/cache make phase1-toolchain
make phase1 BOOT_BLOCK=/path/to/private/qualified/32x/input
make test
make phase1-memory
make phase1-catalog
make phase1-emulator PICODRIVE=/path/to/pinned/picodrive
```

The known local boot input is recorded in the [hardware guide](PHASE_1_HARDWARE_TEST_GUIDE.md). It is required explicitly, hash checked and excluded from tracked source. The mandatory Sega security block's redistribution status is unresolved. The local ROM is hardware-testable, **not a redistribution-cleared release**. No game assets or BIOS bytes are embedded. Mode 1 expands the attached user's BIOS at runtime. See [provenance](../third_party/PHASE_1_PROVENANCE.md).

Exact output paths, relative to `/Volumes/Privat/Projects/little-big-adventure-32xcd`:

| Artifact | Path | Size |
|---|---|---:|
| Diagnostic cartridge | `build/phase1/lba-phase1-diagnostic.32x` | 262,144 B |
| Synthetic raw data track | `build/phase1/lba-phase1-data.bin` | 705,600 B |
| Raw Mode 1 cue sheet | `build/phase1/lba-phase1-data.cue` | 78 B |
| Build/toolchain/source/hash manifest | `build/phase1/build.json` | Generated JSON |
| Main map / size / disassembly | `build/phase1/main68k/program.map`, `size.txt`, `disassembly.txt` | Generated text |
| Sub map / size / disassembly | `build/phase1/sub68k/program.map`, `size.txt`, `disassembly.txt` | Generated text |
| Both SH-2s' map / size / disassembly | `build/phase1/sh2/program.map`, `size.txt`, `disassembly.txt` | Generated text |

SHA-256:

* ROM: `e44bac653becf71e9e320835b8bc9490304e333a9bcfcd95a09986cd96bae2e6`
* BIN: `65e5f20e82939cee45aaa60a74b656a3be691c85d5f9e511682636f0ea8ee3e0`
* CUE: `f941bd9da268d6a69b6e4293dc3fa91acec51d4e4e088721a5abd0b31cc77204`

Fresh output directories `build/phase1-final-a` and `build/phase1-final-b` produce byte-identical cartridge/BIN/CUE files. The disc has 300 raw sectors with deterministic EDC/P/Q parity and a synthetic 2 KiB extent at LBA 32; CRC32 is `38F0A7CE`. It is used from cartridge Mode 1, not as a CD-boot executable. The cartridge is far below the 3,584 KiB used cap and 4 MiB compatibility ceiling.

## Linked memory

| Executable/store | Linked text/image | Writable state / conservative reservation | Planned diagnostic total / cap |
|---|---:|---|---:|
| Main 68000 | 11,708 B | 28 B BSS, 4 KiB low supervisor reserve, 8 KiB stack, 2 KiB scratch | 26,072 / 49,152 B |
| Sub 68000 module | 1,248 B | 4 B BSS, 24 KiB BIOS, 8 KiB stack allowance, 4 KiB Program test allowance | 38,116 / 393,216 B |
| Master + Slave SH-2 image | 2,720 B | 64 KiB transfer arenas, 4 KiB control allowance, two 4 KiB stacks | 80,544 / 196,608 B |
| Main ROM handoff | 82 B | Copied Main program executes in work RAM | Included in cartridge |
| 2M Word RAM | — | 4 KiB low transport reserve + 2 KiB payload | 6,144 / 196,608 B |
| Each framebuffer | — | 512 B line table + 320×224 indexed pixels | 72,192 / 131,072 B |

Main text starts at FF1000, BSS at FF9000, scratch at FFB000 and stack spans FFD000–FFF000. SH code starts at 06000000, test arenas at 06010000, uncached control at 26028000 and separate stacks at 0602A000–0602C000. Sub module starts at 6000, BSS at 18000 and Program test at 20000; BIOS owns its system/interrupt stack conventions. Stack canaries protect Main and both SH-2 stacks. The Sub stack allowance is conservative, not a measured BIOS stack high-water proof. Maps enforce code/state boundaries, zero initialized-data assumptions and regional planning caps. Gaps/reserves are not a combined heap or silently available decoder memory.

## Implemented behavior and validation

The cartridge has conventional MD/32X headers and JUE region declaration, standalone 32X initialization, independent SH-2 startup, controller input, a resident MD font/menu and bounded error reporting. Main explicitly restarts the SH boot ROMs with ADEN retained on entry, observes both BIOS tokens, initializes shared state before releasing Slave and verifies heartbeat progress before permitting CD initialization. The 32X produces a 320×224 indexed framebuffer with a small right-side checker viewport, moving square, flat triangle, bank switching and per-bank old-rectangle restoration.

Mode 1 detects supported Sega BIOS signatures, clears all Program RAM banks while reset/halted, bounds Kosinski decompression, uploads/checks the Sub module while reset/halted, feeds IRQ2, exchanges sequence-numbered commands and enforces 2M Word ownership. CD reads validate the sector header and CRC and stop CDC before RET. Missing-media/read/CRC failures reach the resident menu; retry resets/reloads the service after drive/read failures or a timed-out Sub. Both SH-2s continue running during CD work. No 1M banking is enabled.

The menu covers system status, CPU heartbeats, memory integrity, ROM bandwidth, CD read, end-to-end transfer, framebuffer, concurrent workload and bounded/repeated soak, plus explicit Program→Word, Word→Main, FIFO, DMA, dual-ROM and arbitration tests. Timing/error/checksum/owner fields are displayed on TV. Detailed route and timing definitions are in [transfer benchmarks](TRANSFER_BENCHMARKS.md).

Host result: **64 tests pass**, including every original Phase 0B test. Added tests cover raw-sector EDC/parity and deterministic layout, all external capacities/partition conservation, bounded cross-store reads/transfers, disabled external storage, stale generations, ownership denial, overflow and cross-sector slicing. The C resource tests run with address/undefined-behavior sanitizers. All six external profiles run against all 119 scenes with original lifetimes; compact reports retain every scene and peak, with optional full traces.

Emulator: external native PicoDrive revision `1890c2932234c9d30f4cd3851d02228baae8f09e`, core SHA-256 `fd01977087b6415a2dd4f109c2083b939e4d56aecd9155abff551024a448bfa7`. Controller-driven ROM tests pass for PAL/NTSC cartridge paths, combined CD/Word/FIFO/SDRAM paths, warm reset, missing disc followed by successful reload/retry, corrupted synthetic sector rejection and 30 soak batches (1,800 rendered frames). Full displayed framebuffer/line-table comparison has zero mismatches. Combined NTSC timing uses the same private PAL BIOS fixture and does not qualify a separate NTSC BIOS/hardware combination. Machine-readable evidence is in [validation metadata](research/phase1-validation.json); full local observations/screens remain ignored under `build/phase1/emulator-*`.

## Open acceptance work

No physical console/drive/ODE has been tested. PAL and NTSC cold/reset repetitions, optical missing/bad-disc recovery, long soak, timer calibration, real throughput, latency tails, contention and cache/DMA behavior remain required. This PicoDrive build returns zero SH-2 FRT ticks: rates/occupancy are unavailable, never fabricated. Main refresh latency is coarse; Sub stopwatch samples wrap. The current useful-work proxy excludes waits but does not measure all CPU bus stalls or full Main/Sub occupancy.

The target transfer fixture is a naturally aligned 2 KiB baseline. Larger/multisector and deliberately rejected/misaligned target matrices, complete safe-RAM coverage, four-CPU occupancy instrumentation, 1M banking, PCM/BRAM qualification and all BIOS variants remain unimplemented or unqualified. The resource layer provides ID/store/bounds/generation/transfer contracts, owned-memory adapters and a sector adapter; hardware-specific CD scheduling and external mapping must be bound explicitly. External RAM has no target driver. Platform security redistribution and a fully hermetic host/toolchain supply chain remain open.

These limits mean the original broad Phase 1 hardware acceptance gate remains open; this report does not mark every requested measurement complete. Use the [hardware guide](PHASE_1_HARDWARE_TEST_GUIDE.md) for the next physical run. The roadmap and feasibility gate permit evaluation against a subsequently qualified external profile while retaining semantic coverage, eviction, per-store reserve, fidelity and performance requirements.

Commit identity: the implementation commit is the Git HEAD containing this report (`git rev-parse HEAD`); its exact SHA is supplied in the completion message and post-commit local validation record. A commit cannot embed its own hash in its tracked contents.
