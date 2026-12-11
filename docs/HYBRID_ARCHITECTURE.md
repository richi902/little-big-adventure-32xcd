# Hybrid cartridge / Mega-CD architecture

Decision: 2026-12-10. This is the primary architecture and planning envelope. It is not a report of native boot, hardware timing or complete-game fit. [Phase 0B](PHASE_0B_REPORT.md) separates measured host findings, estimates and unresolved dependencies. Full gameplay implementation remains behind the [feasibility gate](FEASIBILITY_GATE.md).

## Primary target and storage contract

The game boots from a **32X cartridge with Mega-CD Mode 1 support**. Physical cartridge capacity is at most **4 MiB**; at most **3,584 KiB** may be used, leaving **at least 512 KiB** for future development. External cartridge RAM is optional, disabled by default, and subject to an independent qualification record. The no-expansion profile remains the initial diagnostic baseline. See [the external RAM interface](EXTERNAL_RAM_INTERFACE.md) for all six simulated profiles and the separate 1 MiB boot / 7 MiB data partition. The user supplies lawfully obtained original game resources; no original binaries or assets are distributed in this repository. Pure CD boot is an optional secondary target with a separate boot, code-residency and resource-access budget.

Loading screens at room, building and scene transitions are accepted. Preserve canonical player, inventory, quest and scene-mutation state outside scene arenas. Stop or drain scene consumers, release all old scene resources and cold staging, then admit the next scene. Do not retain two complete scene working sets. A permanently available loading/error UI permits retries after eviction.

| Storage class | Proposed contents | Measurement / admission condition |
|---|---|---|
| Cartridge ROM | Boot and native engine code/constants, loading/error UI and directory; prioritized shared resources | Count actual linked text/rodata/load images, directories and alignment. Compare 2/3/4 MiB packing, deduplication and raw versus compressed placement. Enforce the reserve before admission |
| Shared ROM resource candidates | Twinsen bodies/animations, shared NPC bodies, frequently reused bricks, global resources, inventory and dialogue | Rank from recovered references and measured reuse/bytes. Missing semantics remain unknown; a filename or archive size does not establish importance or runtime access frequency |
| CD data | Independently bounded scene packs, resources displaced from smaller cartridges, localization/audio/video data | Versioned manifest, exact source/pack identity, complete dependency closure, bounded chunks and checksums; no arbitrary whole-archive residency |
| Writable console stores | Hot code where measurements justify copying, mutable gameplay state, selected decoded data, queues and bounded scratch | Model lifetimes separately for each physical region and verify with native maps, guards and high-water marks |

Raw ROM data can remove a resident RAM copy when its consumer can use the format and cartridge mapping directly. ROM is immutable: animation poses, transformed vertices, mutable collision changes, queues and workspaces still need RAM. Compressed ROM data still requires a bounded decoder destination/history and consumes read/decode time. Treat direct-ROM execution/access, hot-code copying and resource conversion as measured alternatives. No nominal cartridge bandwidth is assumed.

An independently loadable CD pack must declare every dependency. It can contain its own local resource copy or refer to a verified shared cartridge manifest; the latter is independently loadable only with that declared cartridge version. For optional pure CD boot, shared ROM dependencies need an explicit CD/staging replacement and a new memory proof. It cannot inherit direct-ROM pointer or execute-in-place assumptions.

## Regional planning limits

KiB means 1,024 bytes. These limits include code, stacks, firmware/system reservations, persistent state, scene data, alignment/guards and all temporary allocations live at the same stage. Physical capacities are not a combined heap.

| Region | Physical capacity | Maximum planned use | Capacity left outside planned use |
|---|---:|---:|---:|
| Cartridge ROM | 4,096 KiB | **3,584 KiB** | **512 KiB minimum** |
| SH-2 SDRAM, both CPUs combined | 256 KiB | **192 KiB** | 64 KiB |
| Mega-CD Sub Program RAM | 512 KiB | **384 KiB** | 128 KiB |
| Mega-CD Word RAM | 256 KiB | **192 KiB** | 64 KiB |
| Main 68000 work RAM | 64 KiB | **48 KiB** | 16 KiB |

A reserve is free capacity, not an allocation to borrow silently. The Word RAM cap does not override ownership or 1M-mode per-bank limits. Program RAM is not SH-2-addressable heap space. PCM RAM, framebuffers, MD VRAM, caches and small control stores retain their separate physical constraints in [the memory budget](MEMORY_BUDGET.md). Device buffers are not extra general-purpose memory.

The host simulator must report both steady state and stage peaks. During admission, count compressed input, transfer queues, decoder history/output, conversion scratch and progressively accumulated scene destinations together. During gameplay, include complete render/gameplay queues, animation state and active audio. Reuse an allocation only when the previous consumer has completed. Unknown source sizes, target formats or runtime reachability prevent a full-fit claim even when the known subset fits. See [scene memory analysis](SCENE_MEMORY_ANALYSIS.md) and [worst-case analysis](WORST_CASE_MEMORY_ANALYSIS.md).

## Boot and transfer experiment

Phase 1 must establish **simultaneous 32X and Mega-CD Mode 1 operation from cartridge boot**. Standalone cartridge or standalone CD results do not prove that combination. Use synthetic code/data and audited startup material; do not copy proprietary SDK or BIOS bytes into the repository.

1. Cold/reset boot the cartridge, establish resident Main error/input services and both SH-2 heartbeats, and record the actual ROM mappings and any bootstrap reservations.
2. Initialize the Mega-CD Mode 1 Sub/BIOS services in an explicitly documented startup order and verify continued 32X operation. Verify drive/CDC, Program/Word RAM ownership, PCM and safe internal-BRAM service calls. Missing media or service failure must reach a bounded resident error/retry screen.
3. Verify CD → Sub/Word RAM → Main relay → 32X FIFO/SH-2 DMA data with exact lengths and checksums. Main bridge code runs from work RAM during source/mapping handoffs. Test cartridge reads before, during and after transfers.
4. Compare direct ROM reads/execution against SDRAM copies under active display, both SH-2s, Main ROM access, data ingress and PCM. Verify cache publication and ownership; record total latency and CPU work lost.
5. Repeat on documented PAL and NTSC physical combinations. Keep emulator and optical-drive-emulator results separate from optical-drive evidence. Publish build/cartridge/disc hashes, toolchain/maps, hardware/BIOS identity, counters and failure cases.

The exact initialization sequence, Mode 1 entry conditions, legal ROM mappings and combined-system bus behavior require source/manual verification and real-hardware diagnostics. No bootstrap is implemented by this analysis. [Hardware architecture](HARDWARE_ARCHITECTURE.md), [CD transfer contract](CD_STREAMING_STRATEGY.md) and [Phase 1 procedures](IMPLEMENTATION_ROADMAP.md) define the remaining measurements.

## CPU comparison remains open

Retain all three configurations: **A**, both SH-2s primarily rendering with gameplay explicitly costed on its actual owner; **B**, Master gameplay/animation/transforms and Slave raster/composition; **C**, one SH-2 performing the complete renderer and the other gameplay/animation. C must include camera-dependent transforms, ordering, background repair, polygons, foreground repair and publication in its renderer budget. It is feasible only if that complete workload meets deadlines with the other CPU's pose/state traffic and code/data contention included.

Keep the Mega-CD Sub-68k available for collision data/queries, resource management, audio and additional gameplay processing. Compare bounded batches and immutable results with a sequential behavior reference. Count collision request latency, offscreen state, audio service deadlines, extra copies and buffer lifetime; do not move data merely to make an SH-2 allocation look smaller. No permanent CPU assignment is made before comparable A/B/C measurements. See [rendering strategy](RENDERING_STRATEGY.md).

## Evidence required before gameplay

The [ROM resource budget](ROM_RESOURCE_BUDGET.md) must distinguish measured bytes from engine/conversion estimates and show 2/3/4 MiB selections, deduplication, compressed/direct tradeoffs and the 4 MiB reserve. Scene reports must rank demanding scenes for every recoverable dimension, preserve unknowns and prove complete eviction before the next admission. Cartridge fit alone does not establish decoded scene fit, CPU performance, PS1 semantic compatibility or a complete game.

Proceed with host recovery, pack/lifetime simulation and isolated boot/render/animation diagnostics. Full gameplay starts only after the mandatory feasibility gate has the required complete dependency, memory, fidelity and hardware evidence.
