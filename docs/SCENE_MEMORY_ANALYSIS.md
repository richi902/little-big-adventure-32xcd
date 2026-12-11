# Scene packs, memory and resource lifetimes

Analysis date: 2026-12-10. **Resource byte counts are measured on the host. Target allocations, cache sizes and schedules are estimates. No target execution, workload peak or bandwidth has been measured.** The primary architecture is cartridge boot plus Mega-CD Mode 1, up to 4 MiB ROM/3,584 KiB used and no expansion as the diagnostic baseline; qualified external RAM is optional.

## Independently loadable packs

`make phase0b` recovers all 119 directory rows and writes 119 local packs under ignored `build/phase0b/scene-packs/`. The version-1 `LBA0BPK` host format contains a hashed JSON directory, resource lengths/offsets/hashes, dependency IDs and deduplicated raw payloads with four-byte-aligned offsets relative to the payload region. A scene manifest maps original local slots to payload IDs and retains scene-scoped dependencies. Each pack contains the complete local union, including all model/animation alternatives, grids/overlays, brick libraries/pixels, scripts/actors, sprites and sample slots. It can be read after discarding every previous pack. No shared pack or cartridge dependency is needed for this host roundtrip; ROM is an optional runtime acceleration.

[scene_memory.py](../tools/scene_memory.py) builds transitive dependency closure, rejects missing dependencies and corrupt/overlapping/unreferenced extents, and reads independently built packs. **All 119 were written, reopened, validated and compared byte-for-byte against their input payload maps.** This proves pack integrity, not retail rendering/gameplay equivalence. Packs remain local; [pack metadata](research/phase0b-scene-packs.json) contains sizes/hashes only. The JSON host directory is intentionally inspectable; its bytes are CD storage, not a proposed whole-directory RAM allocation. A native chunked/binary index must replace or stream it with a measured bound.

## Lifetime model

The simulator uses manifest sizes and a configurable regional profile. For every transition it frees all scene and load allocations, checks return to the persistent baseline, and only then starts admitting the next scene. Direct-ROM entries survive as immutable external resources; no scene RAM cache survives. A trace records every allocation/free, current region total, scene begin/eviction and ROM bypass. All scene generations end with an eviction. Code, both SH-2 stacks, Sub/Main stacks, BIOS reservation, persistent state, actor state, renderer scratch, queues and audio are explicit baseline entries.

A serial load reserves the final resource or bounded category cache while compressed input, decoder history/state, output and transfers overlap. It uses at most 8 KiB input/output chunks, a **32 KiB zlib history** and **8 KiB estimated decoder-state/scratch** in Sub RAM. A 4 KiB HQR history cannot be substituted for zlib's history. Word/Main receive explicit staging allocations, including the case where source and destination stores differ. Decoder output can alias its final Sub destination when the profile permits it; it does not allocate an uncounted second full resource. The native decoder has not been selected or measured.

For bounded categories, unique source bytes are measured while residency is capped by the profile. Any single resource larger than a non-streaming cache marks the result unknown. Sample slicing is explicitly enabled; PS1 ADPCM conversion and PCM refill behavior remain unknown. Unknown/null sizes or unmapped categories fail closed with null totals, known lower bounds and explicit reasons. An over-limit known lower bound still fails even if other data is unknown.

## Three comparable scenarios

1. **Raw residency:** full recovered/repacked resources in the profile's destination stores, regardless of optional cartridge placement. This intentionally exposes the cost of retaining every local asset.
2. **ROM reads:** same full-residency model except selected raw scene models/bricks can be consumed immutably by SH-2. All other source data retains a RAM destination. No direct cartridge access is attributed to Sub-68k.
3. **Bounded hybrid:** same mixed 4 MiB selection and code/state assumptions, plus a 32 KiB SH-2 animation cache, 16 KiB SH-2 cache for non-ROM bricks, 32 KiB Sub sprite cold cache, separate 8 KiB SH-2 sprite ingress/draw strip and 32 KiB Sub sample stream cache. Compact source grids/BLK libraries remain in Sub RAM. No dense expanded grid or clean full background is allocated.

Profiles are [raw](../configs/scene_memory_raw.json) and [bounded](../configs/scene_memory_bounded.json); ROM IDs are derived from the exact layout. All scenarios reserve **23,847 bytes** for the largest English/German ID+text bank (TEXT[64/65]), in addition to the estimated Sub baseline. On-demand bank decode/transfer can overlap the same counted load buffers. Font/glyph conversion, modal inventory/holomap/cinematic execution and complete persistent re-entry state remain unproven.

## Regional results — calculated, not hardware measurements

Each value includes baseline, scene residency and live temporaries. Steady and peak maxima may be different scenes; tied region peaks list the first ranked ID. All 119 scenes fail at least one cap in raw and ROM-only residency. All 119 remain within the **bounded model's allocation limits**; this is not a feasibility-gate pass.

| Region | Raw steady KiB | Raw peak KiB | ROM steady KiB | ROM peak KiB | Bounded steady KiB | Bounded peak KiB | Cap KiB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SH-2 SDRAM | 549.79 | 549.79 (scene 13) | 316.56 | 316.56 (scene 13) | 182.89 | 182.89 (scene 43) | 192 |
| Sub Program RAM | 662.37 | 715.88 (scene 42) | 623.35 | 671.35 (scene 59) | 328.93 | 379.29 (scene 0) | 384 |
| Word RAM | 168.00 | 176.00 (scene 0) | 168.00 | 176.00 (scene 0) | 168.00 | 176.00 (scene 0) | 192 |
| Main RAM | 32.00 | 40.00 (scene 0) | 32.00 | 40.00 (scene 0) | 32.00 | 40.00 (scene 0) | 48 |

The bounded model's smallest regional headroom is **4,818 bytes in Sub Program RAM** and **9,332 bytes in SH-2 SDRAM** below their used caps. The separate 128/64 KiB physical reserves remain untouched. Baseline code/stack/state estimates, cache fill policies and complete-renderer scratch must be replaced with native measurements; additional live requirements can invalidate these narrow headrooms.

Word RAM is modeled as two 80 KiB queues plus descriptors with an 8 KiB active transfer: 168 KiB steady, 176 KiB peak. A concrete bank placement must preserve 128 KiB per-bank limits and ownership in 1M mode. Main is 32 KiB steady/40 KiB peak. Neither store is a transparent SH-2 heap. The persistent Sub sprite cache needs explicit bridge traffic into the counted SH-2 strip; its runtime miss/latency cost is unknown.

Machine reports: [raw](research/phase0b-memory-raw.json), [ROM](research/phase0b-memory-rom.json), [bounded](research/phase0b-memory-bounded.json). Full traces remain under ignored build output; committed reports retain trace counts/hashes, every scene's regional result and rankings.

## Limits and next measurements

The 32X framebuffer banks separately hold their indexed images and 512-byte line tables (72,192 bytes each). They are not scene heaps or clean background copies. No full-screen Z-buffer is assumed. The proposed renderer reconstructs damaged regions/foreground runs incrementally from brick sources; full redraw, camera/overlay changes, sort overflow and both alternating-bank damage histories need image/timing tests. Sub compact-grid querying, collision request batching, speech conversion, cache miss behavior and ROM contention likewise remain open.

Scenes 4/118 contain unresolved overlay-cell references. Script opcode/relocation meaning, dynamic dependencies, actor visibility/animation peaks and actual geometry/workspace maxima remain unknown. The model conservatively retains all local assets but cannot establish that every runtime/global dependency is represented. Program RAM BIOS reservation and all linked code/stacks remain estimates. Mode 1 + 32X simultaneous operation is untested. The next step is isolated host fidelity and Phase 1 cartridge/Mode 1 diagnostics; full gameplay remains blocked by [the feasibility gate](FEASIBILITY_GATE.md).
