# Mandatory feasibility gate before gameplay integration

Decision date: 2026-12-10. **Current result: NOT PASSED — all 119 PS1 rows are recovered, but semantic closure and physical target measurements are incomplete.** Full gameplay implementation, including the integrated prison milestone, must wait for this gate. Synthetic boot/transfer tests, bounded resource recovery/conversion and isolated renderer/animation benchmark spikes may proceed to obtain the evidence. A successful prison render alone is insufficient.

The primary gate covers cartridge boot plus Mega-CD Mode 1: at most 4 MiB physical ROM and 3,584 KiB used, with at least 512 KiB future reserve in the no-expansion baseline. Optional external RAM requires a qualified profile and its own boot/code partition proof. Pure CD boot is secondary and cannot displace the primary gate. [Phase 0B](PHASE_0B_REPORT.md) records current host evidence; the Phase 0 observations below describe the initial blocker and must be read with the subsequent recovery report.

Optional qualified external RAM may be used when evaluating this gate. Name the exact qualified profile; preserve every physical-store lifetime/reserve check and separately prove boot/code availability, bus access and transfer costs. The 7 MiB simulation is not 4 MiB ROM plus 7 MiB RAM. Host-only profiles cannot pass the gate.

## Evidence boundary

At the Phase 0 baseline, the supplied SLES-00698 disc's `SCENES.BLK` suffix of **43,414,128 bytes** was unclassified. Scene boundaries, dependencies, actor/model/animation maxima, opcode coverage and decoded working sets were unknown. The [Phase 0B report](PHASE_0B_REPORT.md) supersedes that format status and distinguishes recovered structure from unresolved semantics. The opening 47 blocks are sample-like, not a scene inventory. `GAME.HQR` has an observed decoded entry of 327,998 bytes, larger than SH-2 SDRAM; existing archive compression validation cannot establish scene fit. See [PS1 resource analysis](PS1_RESOURCE_ANALYSIS.md).

The [Jaguar study](JAGUAR_REFERENCE.md) adds DOS-source workload hints, not a substitute corpus: upstream reports up to 304 polygons per body and data for 120 scenes on a cartridge, with incomplete gameplay. Neither number establishes the supplied PS1 edition's scene count, model equivalence or resident peak. Any ranking must identify its recovered coverage and cannot claim a full-game worst case while dependencies remain unresolved. Mark every unknown as unknown; never substitute zero. An optional DOS comparison can inform design, but changing the accepted input requires an explicit scope decision and cannot pass this PS1 gate by implication.

## Accepted transition and subdivision contract

Loading screens at room, building and scene boundaries are explicitly accepted. Default to bounded foreground loads with **complete old-scene resource eviction before the next scene's bulk resources enter RAM**. Two complete scene working sets must not coexist in any collection of stores. A small next-pack directory/header may be inspected first in a bounded slot. Background streaming is optional and needs a documented gameplay-fidelity reason.

1. Finish the current simulation tick; freeze gameplay time for the transition. Snapshot canonical player, quest/inventory, global flags and any per-scene mutations needed on re-entry into reserved persistent storage, using IDs and values rather than resource pointers.
2. Show the permanently resident neutral loading/error UI. Stop old-generation render/audio jobs; drain or cancel CD, DMA and ASIC consumers with deadlines and confirmed ownership. Scene-owned audio is stopped or copied to an explicitly budgeted persistent ring before release.
3. Invalidate resource handles/caches, clear per-bank damage history and release all scene arenas and cold staging. Record that old scene allocations are zero before bulk admission of the new pack. Pending old replies must fail generation checks.
4. Validate the new pack's admission manifest against each physical store. Read/decode bounded chunks into their final destinations where possible, accounting for input chunks, backreference history, output, alignment and scratch. Reuse scratch only after its consumers finish. No hidden whole-archive or full source-plus-converted destination allocation is allowed.
5. Apply canonical state, rebuild handles/collision/occlusion caches, initialize both display banks for the new camera, verify checksums/guards, then unfreeze gameplay. On failure remain on the resident loading/error screen with the snapshot intact; retry/reload from CD. Retaining a recoverable logical snapshot does not require the old resource arena to survive.

Investigate smaller independently loadable rooms, camera regions or spatial cells if a scene does not fit. Each subdivision needs its own transitive resource closure and measured load peak. Preserve actor/script state and offscreen simulation/collision dependencies across paging; an invisible actor can still affect gameplay. Bound interactions across a cell boundary with retained logical state/halos or include the dependency. If that cannot preserve behavior, enlarge the unit or reject the design. Loading screens may hide resource replacement; they do not justify lost scripts, visible holes or changed quest behavior. Precomputed views must cover every reachable camera/ceiling variant or provide a bounded reconstruction path.

## Corpus and demanding-scene selection

Before selecting the architecture, produce a deterministic metadata-only manifest for **every scene and proposed subdivision of the supported input**. Keep copyrighted packs local. Include source hashes, converter/schema versions, scene IDs, dependency closure and unsupported categories. Static references must cover later script-selected bodies/animations, spawned extras, doors, ceiling overlays, inventory/holomap/modal paths and both English/German text/voice use. Where runtime choices cannot be bounded statically, use a conservative union and targeted trace coverage; record remaining uncertainty as a gate failure.

Rank scenes independently by the following dimensions and retain the union of the worst cases, with exact scene IDs and entry/replay states. One largest file does not identify every demanding workload.

| Dimension | Required evidence |
|---|---|
| Residency | Packed/stored/decoded/final resident bytes per resource and physical region; maximum code plus live data |
| Load peak | Old-resource release, manifest admission, compressed read, decompression/history, conversion, cache build, framebuffer initialization, audio and publication stages |
| Characters | Total actor records, simultaneously simulated/animated/visible 3D actors, sprites and extras; unique/shared bodies, poses and animation keys |
| Geometry | Per-body vertices/bones/normals/polygons/corners/materials/lines/spheres; per-frame transformed and clipped primitive totals, not just asset maxima |
| Composition | Foreground/actor overlap, sort size, dirty union and repeated writes, mask/run metadata, full redraw and camera-recenter frequency |
| Gameplay | Scripts/opcode bursts, collision query volume, spawns, moving platforms and required offscreen dependencies |
| I/O | Largest chunk/decoder workspace, seek-heavy transitions and subdivision crossings, audio deadlines and optional ASIC ownership |

Camera traces must distinguish stationary frames, player-triggered recentering, follow/zone/script changes and continuous movement where encountered. Reproduce the maximum plausible concurrent actor/animation states allowed by the data, not just the entry population. Unreachable combinations may be excluded only with recorded evidence; otherwise budget conservatively. If subdivision is required, rerun rankings and transition analysis on the new units.

## Regional peak proof

For each store `r` and load/frame stage `s`, calculate:

`peak[r] = max_s(resident_code + persistent_state + live_scene_data + live_input + live_output + decoder_history + conversion_or_render_scratch + queues_and_audio + stacks + alignment_and_guards)`

Count each physical allocation once when terms alias; provide the lifetime/offset map proving that alias is safe. Sum only allocations live at the same stage, then take the maximum; do not sum stores into a common heap or combine mutually exclusive workspaces as if concurrent. Include firmware reservations, both SH-2s' code/stacks and any duplicated commands/poses in B/C configurations. Framebuffers, Word RAM and PCM remain separate constrained stores.

Every region must stay within its planning cap **with an explicit unallocated reserve**: ROM used ≤3,584 KiB of 4 MiB, SH-2 SDRAM used ≤192 KiB of 256 KiB, Sub Program RAM used ≤384 KiB of 512 KiB, Word RAM used ≤192 KiB of 256 KiB and Main RAM used ≤48 KiB of 64 KiB. [Hybrid architecture](HYBRID_ARCHITECTURE.md) and [memory analysis](SCENE_MEMORY_ANALYSIS.md) define the current envelopes; do not consume the reserves merely to label a pack as fitting. The newly separated 4 KiB canonical-state allowance is provisional; measure complete progression/re-entry state and resize the envelope before acceptance. A decoder requiring the whole 327,998-byte entry in SDRAM fails; host conversion or independent chunks require demonstrated semantic correctness and bounded history.

Deliver linker maps/reserved ranges, generated layout assertions, pack admission reports, byte-exact decoder limits, stage lifetime diagrams/tables, measured stack/arena high-water marks and guard results. Exercise the worst entries/transitions with active audio and injected read/CRC/decode failures, including retries after old-scene eviction. An estimate of final packed size cannot replace this proof.

## Workload and hardware demonstration

Run the same correct-content workload corpus under configurations A/B/C in [hardware architecture](HARDWARE_ARCHITECTURE.md#sh-2-configuration-comparison), with a single-SH-2 diagnostic baseline. Include isolated synthetic stress up to verified original maxima followed by actual converted demanding scenes. Measure gameplay, animation, transforms, primitive/actor sorting, background restore, raster/composition, synchronization, CD/PCM and presentation separately and end to end. Preserve update order and include the proposed gameplay CPU's cost in A.

Compare static-cache storage, dirty restoration, runtime brick spans and offline backgrounds/occlusion metadata, plus full camera redraws. Measure the complete ASIC preparation/conversion/transfer path if it is proposed. Publish bytes moved, contention, median/p95/p99/worst frame and load times, missed presentation deadlines and memory maxima on documented PAL and NTSC physical stacks. Record input hashes, executable/image hashes, toolchain, hardware/BIOS/drive and reproducible replay states. Emulators support debugging; they cannot close hardware timing or ownership gates.

Choose A, B or C only after comparing correct output, regional peaks, total frame time and timing stability. At 20 FPS the render interval is 50 ms; at 25 FPS it is 40 ms, with region-specific presentation scheduling. Longer transition screens are acceptable. A performance shortfall requires a measured design revision or explicit user scope decision before passing; do not silently reduce actor count, materials, simulation fidelity or coverage.

## Pass / fail record

| Check | Current outcome | Evidence needed to pass |
|---|---|---|
| Complete PS1 scene/resource closure | **119 section unions recovered; semantic closure incomplete** | All-scene manifest; no unresolved reachable resource categories |
| Demanding original scenes identified | **Static count/byte rankings delivered; replay/workload states unknown** | Ranked metadata and named scene/replay corpus for every dimension above |
| Regional steady/load/decode peaks | **Three host models delivered; target peaks unproven** | Host admission reports and matching instrumented target maxima with reserve |
| Eviction/state/subdivision behavior | **Host complete eviction tested; native state/retry unproven** | Repeated guarded transitions, canonical state comparisons and failure/retry tests |
| Cache/occlusion/camera correctness | **Unproven** | Reference images and movement/ceiling/modal cases with both framebuffer banks |
| A/B/C and optional ASIC measurements | **Not run** | Comparable hardware workload and timing reports, justified selection |

The pass record must link the actual reports and remaining scope, and explicitly authorize the Phase 4 start only once every required check passes. Until then, conservative loading screens and bounded research spikes are the architecture; full-game feasibility remains undemonstrated.
