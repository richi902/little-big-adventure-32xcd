# Transfer and rendering benchmarks

All target observations in Phase 1 are emulator regressions using synthetic data. Physical throughput, CPU occupancy, latency tails and contention penalties remain **unmeasured**. Do not use emulator wall time as device bandwidth. Raw results, ROM/core hashes and BIOS identity are recorded under `build/phase1/emulator-*/results.json`.

| Menu test | Implemented route | Integrity/ownership check | Timing boundary |
|---|---|---|---|
| ROM bandwidth | Uncached cartridge ROM → Master SDRAM | CRC32 over destination | Whole SH job, including CRC |
| Dual SH-2 ROM | Both SH-2s read the same ROM extent | Separate CRCs must match | Master job including Slave join |
| ROM arbitration | Main reads ROM while both SH-2s read | Main and SH-2 pattern checks | Same job; compare with dual test |
| Sub Program to Word | Sub-local pattern → owned 2M Word RAM | Sub CRC, RET, Main CRC | Sub stopwatch modulo 4096; whole Main request frames |
| CD read | BIOS CDC → Sub-owned Word RAM | Physical MSF/mode header, returned header, exact 2048 bytes, CRC, STOP before RET | Seek/read plus checksum measured in Main frames |
| Word to Main | Owned Word RAM → Main scratch | Bounded resource callback, owner predicate, CRC | Whole request frames; includes preceding Sub pattern generation |
| Main FIFO to SDRAM | Main ROM → 32X FIFO → Master DMAC0 SDRAM | Exact 1024 words and destination CRC | Whole request frames; separate DMA snapshots |
| SH-2 DMA | ROM → SDRAM, auto-request DMAC0 | Natural longword alignment, transfer count zero, CRC | Whole SH job including CRC |
| End to end | CD → Word RAM → Main FIFO → DMAC0 SDRAM | Same synthetic CRC before and after each ownership handoff | Whole Main request frames |
| Framebuffer | Indexed background, bank flips, old rectangle restore, square and flat triangle | Independent emulator oracle for all 256 line-table words and 35,840 displayed pixel words | FRT job/frame counters; VBlank wait included |
| Concurrent | CD read while Master renders, then FIFO bridge | Same CRC and both SH-2 heartbeats retained | Whole request frames, compare isolated read |
| Soak | Repeated ROM CRC plus render; CD/read bridge when initialized | All applicable checks above | Per-batch frames/run count |

Main code and the error/input/font service run in work RAM during Program/Word ownership changes. Both SH-2 programs run from SDRAM. Only Sub uploads request the Sub bus, with reset/halt acknowledgement and module readback CRC. Word RAM stays in **2M mode**; 1M banking is intentionally deferred until the physical baseline is stable. No direct SH-2 access to CD RAM is assumed.

The 2 KiB ROM/disc fixture is CRC32 `38F0A7CE`, polynomial 0xEDB88320, reflected bytes, initial/final XOR all ones. It is generated from big-endian longwords `0x6d2b79f5 ^ (i * 0x10201)`. Test-only extents are word aligned for FIFO/Word RAM and longword aligned for ROM DMA. The memory integrity test covers 32 KiB of a dedicated SDRAM arena. This is not a destructive test of every byte of every physical RAM.

DMAC0 FIFO control uses external DREQ, a fixed 16-bit source and incrementing destination (`CHCR=0x4401`); memory copy uses auto request, 32-bit incrementing source/destination (`0x5A01`). Channels are disabled before reconfiguration. SAR/DAR/TCR/CHCR/DMAOR are snapshotted before timeout handling. DMAOR/CHCR error/completion flags and exact counts are checked. Channel 1 is untouched. These settings are emulator tested; physical request pacing, cache/bus interactions and alignment matrices remain hardware acceptance work. FIFO uses DMAC rather than speculative SH-2 programmed reads of the FIFO.

SH-2 FRT ticks use the internal clock divided by eight. The Master extends its 16-bit timer while idle and during waits; its reported useful-work fraction excludes FIFO/DMA/join/VBlank waits, **not all bus stalls**. It is a software occupancy proxy, not a measured CPU utilization percentage across all four CPUs. Slave timing covers its ROM-read/CRC job. Main refresh counters are pumped while polling and give one-refresh whole-request latency. BIOS/CD watchdogs have both elapsed-time and spin limits where the caller retains control; the Main watchdog supervises BIOS calls that can stall the Sub.

The installed PicoDrive core returns zero SH-2 FRT counts, so SH throughput and work fraction are unavailable (`FFFFFFFF` on TV). A zero latency frame delta means below the one-refresh quantization, not zero transfer time. The Sub stopwatch sample is modulo 4096 at approximately 32.552 kHz; it cannot represent an entire seek. There is deliberately no fabricated MB/s table. Main ROM and CD routes lack calibrated per-stage occupancy counters; those are remaining instrumentation/physical measurement work.

Run the same sequence on documented PAL and NTSC hardware with isolated and concurrent loads. Capture bytes, total elapsed ticks/frames, CPU useful/poll/join counters, checksum, alignment, owners, DMA snapshots and timeout errors. Report medians, p95/p99/worst and all failures over repeated requests. Larger-size sweeps, random ROM access, 1M banking and full four-CPU occupancy instrumentation are still required before selecting a production transport or passing the feasibility gate.

## Observed emulator latency

Single-run refresh deltas include the defined whole-request work. These are regression observations, not calibrated bandwidth; zero is below one-refresh resolution.

| Test | PAL frames | NTSC frames |
|---|---:|---:|
| 32 KiB SDRAM integrity | 8 | 9 |
| 2 KiB ROM copy + CRC | 0 | 0 |
| 120 framebuffer jobs | 65 | 124 |
| 2 KiB FIFO/DMA | 0 | 1 |
| 2 KiB ROM DMA | 0 | 0 |
| Dual ROM read | 0 | 0 |
| ROM arbitration | 0 | 0 |
| 60-job ROM/render soak batch | 60 | 60 |

| Combined test | PAL request frames |
|---|---:|
| Program to Word, including initial RAM clear/BIOS startup | 187 |
| Word to Main, including Sub generation | 6 |
| CD to Word | 19 |
| CD to SDRAM | 19 |
| CD + concurrent render + SDRAM | 19 |

SH-2 FRT-derived throughput/work fraction is unavailable in every emulator run. Render tests sample the last full Master render job, both with and without active CD reads; the concurrent test retains that render timing rather than mislabeling it as transfer bandwidth. The NTSC combined run uses the same private PAL BIOS fixture. Missing-disc failure followed by tray reload and successful retry, CRC rejection, warm reset, and 30 soak batches pass. See [validation metadata](research/phase1-validation.json) and the [hardware guide](PHASE_1_HARDWARE_TEST_GUIDE.md).
