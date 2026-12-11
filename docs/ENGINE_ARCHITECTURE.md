# Engine architecture proposal

Status: Phase 0 design, 2026-12-10. No engine implementation or hardware execution is included. **Verified** facts cite the upstream analysis. **Proposed** interfaces and budgets are experiments to validate; they do not assign processors permanently.

Primary deployment is a 32X cartridge game with Mega-CD Mode 1, optional qualified external RAM disabled by default, at most 3,584 KiB used in a 4 MiB cartridge. Pure CD boot is optional. [Hybrid architecture](HYBRID_ARCHITECTURE.md) separates ROM-resident resources from scene-local CD data; host analysis does not yet establish native runtime fit.

## Native execution boundary

The eventual engine compiles gameplay, rendering and device code for the machine's processors. It interprets original life/move gameplay bytecode as the original engine does; this is a native game engine, not emulation of a DOS PC or PlayStation. It must not depend on original x86/MIPS executable code, BIOS images, proprietary SDK libraries or a host ScummVM runtime.

Use [the selectively adapted TwinE LBA1 core](UPSTREAM_ANALYSIS.md) as the primary semantic base. The following boundary is the proposed replacement for ScummVM Common/Graphics/Audio/Engine services. CPU distribution belongs to the [hardware experiment plan](HARDWARE_ARCHITECTURE.md), and may change without changing logical ownership.

```mermaid
flowchart TD
  DATA[User supplied originals] --> INSPECT[Host inventory and validation]
  INSPECT --> CONVERT[Offline edition adapter and pack builder]
  CONVERT --> ROM[Cartridge code and prioritized shared resources]
  CONVERT --> DISC[Scene packs and audio on deterministic CD]
  ROM --> PACK[Verified scene pack and resource handles]
  DISC --> IO[Mode 1 CD service and bounded transfer queue]
  IO --> PACK
  PACK --> SIM[Simulation: scripts, movement, collision, animation]
  SIM --> DRAW[Immutable render commands]
  DRAW --> RENDER[Background restore, polygons, occlusion, UI]
  SIM --> SOUND[Audio event queue]
  SIM --> SAVE[Versioned save state]
```

This describes data flow, not one mailbox transaction per box. Keep tightly coupled simulation stages on one owner initially. Do not copy entity state between processors every stage or split an individual script instruction across CPUs.

## Host conversion and edition adapters

**Proposed:** distinguish an input adapter per proven edition from one common target pack format. DOS HQR parsers in the recommended source provide semantic guidance; retail PS1 resources must first pass independent structure and semantic validation. Fail explicitly for unknown serial/hash/layout rather than accepting a matching filename.

The host builder should:

1. Identify input edition, record per-file SHA-256 and source paths locally, and inventory archives without altering originals.
2. Validate every table, resource count, compression length and reference. Expand resources on the host where it reduces target runtime and transient RAM. Retain original IDs in conversion metadata.
3. Walk each scene's actors, life/move scripts, grids, block libraries, ceiling changes, sprites, models, animation actions, dialogue and audio references. Include resources reachable later, not only those present at scene entry. If static reachability cannot bound a script-selected resource, use a conservative union or an explicit streaming dependency.
4. Emit target-endian aligned model/animation records, compact collision columns, scene scripts or validated equivalent bytecode, brick/mask spans, localization indexes and audio blocks. Keep a versioned schema and converter identity.
5. Deduplicate content and compare direct-ROM and compressed placement for 2, 3 and 4 MiB capacities, including directory/alignment overhead and a 512 KiB development reserve. Produce per-region resident/peak memory requirements and CRC/hash metadata. Reject oversize packs before building an image. Report retained, rescaled and transcoded content explicitly; preserve original models/animation semantics rather than silently dropping materials or events.
6. Build a deterministic cartridge layout, sector layout and manifest from user data plus source-built code. Generated proprietary payloads and disc images remain ignored, local artifacts.

Phase 0B implements host inventory, packing and lifetime analysis; see [the report](PHASE_0B_REPORT.md) for actual format/dependency coverage. A complete target converter, console loader and release image builder remain roadmap requirements. DOS/PS1 byte equivalence and semantic equivalence are separate assertions. A successful decompression establishes neither scene correctness nor language mapping.

## Runtime modules and ownership

| Module | Proposed responsibility | Boundary / lifetime |
|---|---|---|
| `platform` | Boot, interrupt ownership, timers, pads, video mode, crash dump, memory map | Hardware-specific, explicit timeout and error results. One owner per device. |
| `resource_service` | Sector requests, CRC, bounded queue, cancellation and pack admission | Resource handles are IDs/offsets and lengths, never remote raw pointers. Evict old scene resources before bulk loading the next; preserve canonical state and resident retry/error UI if admission fails. |
| `scene` | Actors, zones, tracks, flags, compact grid and scene dependencies | Scene arena resets at a controlled transition; persistent hero/inventory state lives outside it. |
| `simulation` | Input latch, life/move scripts, movements, animation events, collisions, extras, scene transitions | Initially sequential and deterministic. Preserve original update order and side effects before scheduling jobs. |
| `render_frontend` | Camera, actor pose evaluation, visibility, material selection, primitive ordering, damaged rectangles | Emits bounded immutable commands, tagged by frame/scene generation. Does not mutate gameplay state. |
| `render_backend` | Target pixels, clipping, polygon fill, background cache restoration and foreground masks | Benchmark alternative backends and framebuffer formats. Bounded scratch owned by backend. |
| `ui_text` | Menus, inventory, holomap interface, font layout, English/German text | Separate language selection from speech language; test umlauts, ß, wrapping and controller prompts. |
| `audio` | Voice/SFX/music event arbitration and device buffer refill | Owns sample buffer lifetime. Async completion carries generation IDs so scene change cannot reuse live data. |
| `save` | Persistent logical state, serialization, checksum, revision compatibility and backup-RAM transaction | No pointers or compiler struct dumps. Validate free space and BIOS-managed directory overhead. |

`src/common/` is for explicitly shared protocol constants and endian-safe records. It must not become an assumption that all memory is globally coherent. SH-2 caches and physical memory ownership remain part of the platform contract.

## Simulation and timing

**Verified:** current TwinE defines 20 FPS by default and increments its game timer per main loop, while standalone twin-e uses a 50 Hz delay. See [source evidence](UPSTREAM_ANALYSIS.md). Consequently, “use VBlank as game tick” is not a verified preservation strategy.

**Proposed:** first record a reference sequence for walking, turning, jumping, attack hit timing, animation keyframes, script waits, collision and scene triggers. Reproduce it with fixed simulation units. Convert PAL/NTSC VBlank counts to a stable timebase with integer/fractional accumulation; schedule presentation independently. At 50/60 Hz display, a 20–25 FPS render may require uneven frame repetition. Never change movement speed simply because a scene renders faster or slower.

A bounded simulation update should latch input, execute original-order actor/script/physics actions, collect immutable audio/render events, then commit scene transitions at a safe boundary. This ordering is a starting hypothesis: preserve actual upstream ordering and original trace outcomes rather than imposing a cleaner sequence that changes NPC behavior. Cap script work only through yielding rules that preserve semantics; arbitrary opcode dropping is unacceptable. Watchdog diagnostics should identify actor/opcode/offset on a nonterminating script.

## Fixed-point, binary safety and portability

TwinE uses integer sine tables and Q14-style matrix products with 1024-unit LBA1 angles, and some 64-bit intermediates. Keep those conventions until numeric comparison passes. Establish signed overflow, division rounding, saturation and negative right-shift behavior in small host fixtures before replacing expressions with faster SH-2 instructions. 68000 has different alignment and performance constraints from x86; SH-2 has no PS1 GTE.

Decode little-endian source bytes explicitly. Target packs can choose a documented target byte order but must not use compiler padding, C++ object layout or unaligned cast loads. Validate indices, script jumps and backreferences against enclosing lengths. `uint32_t` offsets and generation-tagged handles allow relocation; pointer-bearing source arrays do not.

## Memory and scene transitions

The [hybrid planning caps](HYBRID_ARCHITECTURE.md) govern experiments: ROM 3,584 KiB used; SH-2 SDRAM 192 KiB; Sub Program RAM 384 KiB; Word RAM 192 KiB; Main RAM 48 KiB. The [physical memory budget](MEMORY_BUDGET.md) keeps the stores and hardware capacities distinct. Separate code, permanent tables, canonical gameplay state, scene arena, renderer scratch, transfer slots and audio rings; track both high-water marks and guard corruption. For the steady-state frame, aim for zero dynamic allocation. Loading screens at room, building and scene transitions are explicitly accepted. Bounded foreground loading and complete eviction of scene-local resources are the default; do not keep two complete scenes in RAM. No background streaming is required unless a measured gameplay-fidelity dependency demands it. Admission must count compressed input, decompressed output/history, mask/model workspaces, queued DMA, active speech and persistent state, not only the final pack size.

**Verified reason for redesign:** expanded upstream grid storage alone is 200 KiB, and a single 640×480 8bpp image is 300 KiB. Reducing the output to 320×224 is necessary but does not reduce collision geometry or all model/script data automatically.

**Required lifetime contract:** stop issuing old-generation jobs, drain or cancel device transfers with deadlines, preserve player/global/re-entry state as IDs and values outside the scene arena, release scene-local arenas, load and verify new pack incrementally, reconstruct mutable state, then present. The neutral loading/error screen must be permanently resident. Failed loads retain the canonical snapshot and allow retry/reload, rather than requiring old resource pointers to remain valid. See the [stage-by-stage transition contract](FEASIBILITY_GATE.md#accepted-transition-and-subdivision-contract).

Investigate independently loadable rooms/camera regions/spatial cells when full-scene closures exceed a regional cap. Preserve offscreen scripts, collision and actor state across resource replacement; visual paging must not suspend required gameplay behavior. Include cross-boundary dependencies and camera/ceiling variants in each closure. A subdivision that cannot preserve those semantics is not an acceptable memory optimization.

## Rendering integration

The original composition is background bricks, sorted actors/extras, and foreground masks. A clean static scene image alone is insufficient for actor occlusion, changed doors, ceiling changes, camera recentering or animated sprites. Cache the static view, track changed rectangles, restore those from a clean source, draw actors and repair foreground occlusion. Rebuild invalid regions when world/camera state changes. See [renderer alternatives and tests](RENDERING_STRATEGY.md).

Preserve original polygon materials, line/sphere primitives, shadows and animation-driven render state through explicit coverage tests. Offline downsampling of static art must be documented and reproducible; runtime polygon models should retain their source topology unless measured constraints justify an explicit, reviewed conversion. Text readability at half horizontal and less than half vertical DOS resolution requires designed font/layout policy.

Parallel rendering is optional. Before adding a slave job, measure serialization, cache synchronization, shared SDRAM traffic, framebuffer arbitration and join overhead. An immutable pose or primitive packet is safer than concurrent writes to the actor database; separate screen regions or disjoint workspaces are safer than unsynchronized scanline writes. Benchmark alternatives before freezing a renderer or CPU owner.

## Audio and saves

Audio events carry resource ID, priority, position, loop and start/stop generation. The device layer decides PCM/CDDA/PWM placement after throughput tests; it must not block simulation while polling a read indefinitely. Music, speech and SFX share finite bus/storage bandwidth even when output devices differ. See [audio strategy](AUDIO_STRATEGY.md) and [CD strategy](CD_STREAMING_STRATEGY.md).

The DOS logical save payload is compact: source writes versioned scalar fields and small flag banks. It is not a RAM snapshot. Preserve this logical state in a new backup-RAM wrapper with schema version, payload length, sequence and checksum; implement two valid generations only if actual free capacity allows. Do not overwrite another title's files, assume all nominal backup RAM is free, or claim retail PS1 save compatibility. Round-trip a scene transition, inventory, flags and language options, then test interrupted writes on real hardware.

## Validation gates

Before importing core code: finish source-file license audit, establish compiler/ABI/link-map report, and pass Phase 1 transfer/cache/video diagnostics. Before accepting retail PS1 as an input backend: validate complete archive table bounds plus decoded bricks, models, animations, scene scripts, dialogue and audio, then compare gameplay semantics across editions. Before full gameplay implementation, pass the [mandatory all-scene feasibility gate](FEASIBILITY_GATE.md), including the most demanding identifiable original scenes, temporary loading/decompression peaks and measured CPU placement. Isolated diagnostic/conversion/rendering spikes may gather this evidence; the remaining PS1 semantic checks and unmeasured native costs prevent a pass despite the recovered section boundaries and host simulations.

Use generated synthetic fixtures in Git. Keep original-data regressions local and opt-in; record hashes/statistics and test procedures without storing copyrighted output. Host parser tests establish arithmetic/bounds behavior only. Native boot, bus correctness, CD timing and frame budgets require instrumented full-stack hardware results. See [independently testable roadmap](IMPLEMENTATION_ROADMAP.md).
