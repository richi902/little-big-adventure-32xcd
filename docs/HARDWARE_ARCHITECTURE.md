# Hardware architecture: constraints and experiments

Research date: 2026-12-10. **Verified** means a manual or inspected source establishes the stated fact. **Reported hardware evidence** means a neighboring project's report, not a test of this project. **Proposal** and **estimate** require measurement. No LBA boot image or hardware run exists in Phase 0.

The primary boot/storage configuration is a 32X cartridge (4 MiB maximum, 3,584 KiB used maximum) with Mega-CD Mode 1 support and no expansion in the diagnostic baseline. Optional qualified external cartridge RAM is supported architecturally. Pure CD boot is secondary. [Hybrid architecture](HYBRID_ARCHITECTURE.md) defines the regional planning caps and the combined-hardware bring-up gate. Existing standalone CD-loader evidence below establishes protocol ideas only; it does not prove combined Mode 1/32X operation.

## Physical boundaries

The 32X has two SH-2s, shared 256 KiB SDRAM, two 128 KiB display/draw buffers, a 256-entry palette and 4 KiB cache per SH-2. Its bitmap VDP has no polygon engine. Shared cache contents are not coherent. Register access and cross-CPU publication require cache-through access or explicit cache management. Communication registers total eight 16-bit words; assign each word one writer. The 68000 can feed the DREQ FIFO and SH-2 DMA channel 0 receives it. SDRAM burst reads and sequential framebuffer writes have different costs from random reads and writes. These are architectural facts, not measured application bandwidth. [Sega 32X Hardware Manual, §§2.2, 3.2, 3.5, 4.4](https://consolemods.org/wiki/images/e/e9/32X_Hardware_Manual_1994_Sega_text.pdf).

Mega-CD Program RAM, Word RAM and PCM RAM are distinct devices. In Word RAM 2M mode, Main and Sub exchange ownership of the entire 256 KiB; 1M mode provides two exchanged 128 KiB banks. Program RAM access by Main involves the Sub bus/halt and banking rules, so it is not transparent shared application RAM. The ASIC uses Word RAM for stamp/trace-vector graphics. [Sega Mega-CD Hardware Manual, mapping and rotation/scaling chapters](https://manuals.plus/m/567c549856ca677c7dea24a9dbb1e961c413d357e078942336ded8bf9e46e83b.pdf).

## Provisional responsibility matrix

| Component | First diagnostic role | Candidate game role; decision gate |
|---|---|---|
| Main 68000 | Cartridge boot supervisor, Mode 1 initialization, pad input, MD debug screen, Word RAM/FIFO bridge | I/O, BRAM requests, UI and coarse resource transfer; keep simulation elsewhere unless profiling favors a split |
| Sub 68000 | Mode 1 drive service, CDC validation, ownership and PCM service | Collision data/queries, resource management, audio, decompression, preprocessing and additional gameplay remain candidates; measure deadlines and transfer costs against SH-2 alternatives |
| Master SH-2 | Receive checksum-tested payload; single CPU render benchmark | One authoritative scene/simulation owner and draw-list builder; compare code/data residency before committing |
| Slave SH-2 | Independent heartbeat, memory and cache tests | Coarse transform or raster jobs; retain single SH-2 fallback if contention outweighs gain |
| MD VDP | Small resident diagnostic font and progress display | Menus/text or selected cached layers; palette and occlusion fidelity decide |
| 32X VDP | Packed-pixel test image, palette and safe flips | Primary 320×224 software-rendered scene; renderer remains experimental |
| Mega-CD ASIC | Isolated stamp/trace-vector benchmark | Optional background transformation or data-layout work only if end-to-end gain survives conversion and bus cost |
| Mega-CD PCM | Synthetic loop and refill test | Converted effects and speech; music alternatives evaluated separately |
| CDDA | Synthetic audio-track playback test | Original music when loading schedule permits |
| Z80 | Defined stopped/running state, bus-request diagnostics | Optional YM2612/PSG driver; keep unnecessary 68k-bus accesses out of transfers |

Establish a sequential reference for entity state, AI, collision and scripts before measuring coarse offloads. The Sub-68k remains available for collision data/queries and additional gameplay alongside resources/audio; no candidate assignment becomes permanent before the A/B/C comparison. A coarse immutable draw list and one completion per job are easier to budget than per-entity messages. Parallel opportunity exists between CD service, resident PCM playback, Main input/UI and SH-2 computation; that does not make all their memory accesses independent.

## SH-2 configuration comparison

Both SH-2s are available to gameplay, animation and rendering; dedicating both to rendering is not a requirement. Keep the matrix above provisional. The required comparison is:

| Configuration | Work placement to benchmark | Principal decision costs |
|---|---|---|
| **A: both SH-2s primarily render** | Coarse transform/raster batches on both SH-2s; benchmark gameplay/animation on a specified Main or Sub 68000 owner, including its I/O/audio duties. If time-sliced on SH-2 instead, record that variant and all CPU time. | Can gameplay meet original timing on its actual owner? Measure state/draw transfer, code residency, both renderers' bus contention and joins; do not assume gameplay is free. |
| **B: Master gameplay/animation/transforms; Slave raster/composition** | Master owns authoritative state and constructs ordered primitive batches; Slave restores background, fills polygons and repairs foreground occlusion from immutable commands. | Transform/raster balance, command-buffer peak, publication/cache cost, dependencies between restoration and foreground repair, and time Master waits for scratch/frame reuse. |
| **C: one complete renderer; other gameplay/animation** | One SH-2 owns camera-dependent transforms, ordering and complete composition; the other owns simulation and animation poses. | Renderer saturation versus simpler ownership, pose-packet size/copying, code/cache contention, synchronization and whether animation/transform boundaries duplicate work. |

Use the same actor counts, source poses, cameras, material coverage, audio/load schedule and output-correctness checks. A fully single-SH-2 diagnostic provides the baseline. Record each processor's useful work, idle/join time, shared-memory traffic, regional working sets, complete frame latency and sustained presentation rate. Overlap across ticks must preserve simulation order and bound queued frames; never infer frame time by simply adding nominal processor MHz or taking the maximum of isolated timings.

**Selection remains open:** no configuration has been measured here. Begin by implementing the proposed isolated single-SH-2 diagnostic pipeline, then compare A/B/C before the [mandatory feasibility gate](FEASIBILITY_GATE.md) permits gameplay integration. Prefer predictable tail times and memory reserve when throughput is similar. The [Jaguar study](JAGUAR_REFERENCE.md) supports profiling geometry/ordering and background repair separately from raster filling; it does not select a 32X CPU split.

## Communication and contention experiments

Proposed messages carry protocol version, session, sequence, opcode, bounded byte count, destination ID and result. Publish payload first and ready sequence last; consume completion only when session, sequence, status and memory ownership all agree. Keep live engine state in one memory domain. Avoid reading SDRAM flags in tight cached polling loops. Use an uncached control block, 16-byte aligned ownership boundaries and explicit invalidation before consuming DMA-written payloads; a compiler `volatile` qualifier alone does not solve cache consistency.

Measure these independently with synthetic patterns: direct cartridge sequential/random reads, ROM execution versus SDRAM hot-code execution, simultaneous Main/SH-2 ROM access, Mode 1 mapping interactions, cache-hit execution; SDRAM sequential/random reads and writes; framebuffer word/long writes and read-modify-write; single versus dual SH-2; DMA active versus idle; active display versus VBlank; Main FIFO producer with and without MD VDP upload. Record cycles, bytes, CRC, CPU work lost and tail latency. Do not extrapolate nominal bus width into a usable MB/s figure.

## SH-2 DMA configuration gate

No `CHCR` or `DMAOR` implementation was found in the inspected GTA/SOM source trees. Their CDC DMA and MD VDP DMA are different controllers and cannot supply an SH-2 channel configuration.

For each new SH-2 DMA experiment: disable the channel before reconfiguration; use longword accesses for DMAC registers and byte accesses for DRCR; clear stale TE/error flags using their documented read-then-clear rules; set source, destination, count, transfer size, address modes and request selection explicitly; enable only after receiver and producer agree on length. Preserve another channel's state. Record CHCR, DMAOR, SAR, DAR, TCR and DREQ status on timeout before any recovery. Validate transfer counts and FIFO padding separately from logical bytes. [Hitachi SH7604 Hardware Manual, §§9.2, 9.5](https://antime.kapsi.fi/sega/files/sh7604.pdf#page=251).

No magic CHCR value is endorsed by Phase 0. Phase 1 must verify the bit-level channel-0 external-request setup against both manuals, then disassemble the built code and test it on the target hardware.

## Local reference evidence (read only)

Paths below are relative to `/Volumes/Privat/Projects/`. Revisions identify the inspected HEADs, not an assertion that all historical results apply to HEAD.

| Reference | Revision and evidence | Applicable lesson / limitation |
|---|---|---|
| `gta-mega-cd` | `ae36cba0ee0f97a3657dc8fa199dd55759ff170b`; `src/geometry_cd.c:35–94`, `src/geometry_main.c:340–355` | BIOS/CDC waits use deadlines and bounded spins; all exits stop CDC. Boot replies are bounded. Source evidence, not LBA hardware validation |
| `gta-mega-cd` | `docs/phase-0p-hw2-report.md:5–79` | Reported photographed error states distinguish local VBlank watchdogs from ownership errors. Error names alone do not identify failing hardware |
| `som-mega-cd` | `0ed60b8e9da7f745f01d8c74f37778191b5a277b`; `src/boot-sub.c:33–70` | `owner_settles()` polls MEMMODE with both timer and iteration limit after mode/ownership changes; emulator instantaneous transitions are insufficient |
| `som-mega-cd` | `src/cd-main.c:181–291`, `src/cd-sub.c:60–90,118–177,219–259` | ARM before DMNA; sector/header/count checks; stop CDC and verify inactivity before RET; exact-file CRC; drain reply before reuse; cancel/recover rather than unsafe ownership theft |
| `som-mega-cd` | `docs/hw10-referenz.md:3–20` | Prior report says HW10 (`e461d95`, tag `hw10-reference`) ran on PAL Mega-CD Model 2 with JP regionfree BIOS. Its ISO SHA-256 is `52b820a628a3c3ed3a2bb7b1bb52c4f12ec1885c759bfceb1a19e4b1b7077857`. This narrow platform result is not NTSC or 32X-CD proof |
| `som-mega-cd` | `docs/hardware-r23-korrektur.md`, sections evidence/comparison/emulator checks; `src/pcm.c:32–46` | Reported physical hang after gratuitous R23=0 and a subsequent VDP access escaped Genesis Plus GX and BlastEm tests. Initialize only needed VDP registers; configure all DMA fields immediately before real DMA. PCM writes include hardware pacing |

GTA was clean when inspected; SOM already had modified `src/mode1/*` files. They were not changed or used to establish the standalone CD-loader findings above; those findings do not establish this project's primary Mode 1 cartridge boot. Neither root contained a discoverable license file during the bounded file-name search. Reuse protocols and diagnostics as concepts; do not copy source without confirming permission/license compatibility. No reference project was modified.

## PAL, NTSC, save RAM and crash behavior

Use a timer-based simulation clock with separate presentation scheduling. At nominal 50 Hz, 25 FPS is two refreshes; at nominal 60 Hz, 20 FPS is three. A 25 FPS NTSC presentation needs alternating hold counts. Keep 320×224 for both; do not derive movement, speech or timeouts from a fixed number of VBlanks. Validate detected region, actual timer frequency and safe VBlank flip behavior. The MD VDP supports distinct PAL/NTSC vertical modes and region-dependent DMA opportunity. [Sega Genesis Software Manual, display modes and DMA](https://segaretro.org/images/9/95/GenesisSoftwareManual.pdf).

Use Mega-CD BIOS backup-RAM services and query free blocks, format/status and directory overhead. Reserve no entire 8 KiB internal BRAM device for the game: other titles and BIOS metadata share it. A compact versioned save with checksum is a proposal; measure full progression state before specifying its size. Handle full/unformatted RAM without modifying unrelated saves, and test power interruption with disposable test records.

Resident failure UI must not need Word RAM, streamed text, a running Sub or a running SH-2. Show CPU/stage/error, last sequence, ownership, transfer bytes, DMA snapshot, PC/SR where available and build ID. If a hardware access itself can stall the processor, use progress colors/tones from the preceding safe stage and independent heartbeat counters. No timeout can recover software whose CPU is stopped indefinitely on a bus access.

## Phase 1 measurement release gate

Use only generated test data and synthetic sound. Require cartridge boot with all four processors live, Mega-CD Mode 1 data/PCM/BRAM operation and cartridge reads under the same run. A run record must contain commit, toolchain/build IDs, cartridge and disc hashes, console/32X/Mega-CD models, BIOS identity, video region, start/reset method and photographs or capture plus machine-readable measured counters. Require PAL and NTSC physical runs before claiming both. Emulators are regression targets, not substitutes. Precise procedures and pass/fail conditions belong in the implementation roadmap.
