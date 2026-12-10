# Worst-case memory and demanding-scene analysis

Analysis date: 2026-12-10. This ranks **all 119 structurally recovered retail PS1 scene rows**. Numbers are host byte/count measurements or profile arithmetic; scene names, reachable runtime maxima and hardware frame/load times are unknown. A scene's static actor count is neither visible-model count nor simultaneous animation count.

## Independent measured rankings

| Dimension | Top three scene IDs: values | Unit |
| --- | --- | --- |
| Actor records | 40: 68, 41: 40, 8: 34 | records |
| Non-sprite actor records | 40: 37, 116: 20, 11: 19 | records |
| Local model entries | 12: 38, 13: 36, 42: 35 | entries |
| Local animation entries | 42: 171, 13: 169, 12: 168 | entries |
| Track + life scripts | 13: 5,181, 40: 4,878, 11: 4,511 | bytes |
| Brick descriptors | 117: 648, 4: 605, 65: 604 | bricks |
| Normalized brick pixels | 59: 152,430, 65: 148,073, 4: 147,670 | bytes |
| Nonempty cells in one grid variant | 8: 9,824, 0: 8,923, 117: 8,851 | cells |
| Original decoded section union | 42: 935,670, 12: 935,622, 2: 901,602 | bytes |

The corpus's largest individual scene body is **9,332 bytes** and its largest animation **7,928 bytes**. These are stored decoded-record sizes, not transform/pose workspace requirements. Scene 40 has 68 actor records, of which 31 have the sprite flag and 37 are non-sprite records; it does not establish 37 simultaneously visible/animated models. Scene 0's 23 records cannot be used as a full-game cap. Scene 8's base grid has 9,824 nonempty cells and a 24,134-byte compact grid payload; that supports investigating indexed queries rather than allocating a 204,800-byte dense grid.

The largest full original decoded union is scene 42 at 935,670 bytes. Host pack size also includes normalized pixel layout, local slot/dependency metadata and directory overhead. These are sequential CD load quantities, not instructions to allocate a whole pack in any console RAM region. Full rankings and per-scene structure are in [the summary](research/phase0b-summary.json) and [inventory](research/phase0b-resource-inventory.json).

Retain the union of demanding IDs **0, 2, 4, 8, 11, 12, 13, 40, 41, 42, 43, 59, 65, 105, 116, 117, 118** for later reference-image and hardware replay selection. Scene 43 enters through the bounded SH-2 residency ranking; scene 0 through compact overlay grids/Sub peak and a dense introductory workload. The exact replay states remain to be captured. Do not rank only by one largest pack or combine unrelated maxima into an asserted frame.

## Regional peak stress

| Model | Worst SH-2 peak bytes / scene | Worst Sub peak bytes / scene | Result |
| --- | --- | --- | --- |
| raw | 562,988 / 13 | 733,065 / 42 | over_budget |
| rom | 324,156 / 13 | 687,459 / 59 | over_budget |
| bounded | 187,276 / 43 | 388,398 / 0 | within_modeled_limits |

These values include the current profile's code/stacks/persistent state, active EN/DE text bank and decoder/transfer buffers. They are estimates driven by measured resource sizes, not Jaguar allocations or measured target high-water marks. Every known raw/ROM-only scene exceeds a regional cap. The bounded result demonstrates an allocation envelope worth testing; it says nothing about whether the cache miss rate or renderer meets 40–50 ms frames.

A dense 16-bit collision grid alone is 200 KiB, already larger than the **192 KiB SH-2 used cap** before code/state. Adding that grid to the bounded Sub design would add 204,800 bytes to a region with only a few KiB of modeled headroom, so it must replace the compact representation rather than coexist. A packed four-bit collision field is 51,200 bytes before query indices or mutation state; source cell kinds/materials and all overlays must be preserved before selecting it. Derive compact/collision-only structures offline or query indexed columns, then measure cache/query latency and Sub/Main/SH-2 traffic.

The Jaguar's 576/384/200/80/32/12 KiB reservations total 1,284 KiB. They are capacities, not a workload peak and not a budget to copy. [The Jaguar comparison](JAGUAR_REFERENCE.md) compares direct ROM, bounded caches, compact grids, viewport reconstruction, column/run iteration, raster batching and reusable body scratch. Its source-reported DOS cell/polygon maxima remain separate from this PS1 corpus. No Jaguar GPU/blitter timing selects an SH-2 assignment.

## Unknowns that still block a full-game claim

| Unknown | Why it matters | Required evidence |
|---|---|---|
| Overlay cells: scenes 4/118, variant 1, 14 distinct unresolved selectors each | Collision/ceiling rendering may require another mapping or library context | Trace retail loader/overlay selection; validate reconstructed image/state |
| Life/track opcode and relocation semantics | Later body/animation changes, spawns and offscreen dependencies may exceed initial state | Complete parser/semantic coverage plus conservative dependency union and replay traces |
| Model polygon/material/bone and animation-key semantics | Body byte size cannot price transformations, sort/raster queues or pose snapshots | Decode/convert fields, compare poses/images, measure exact workspaces |
| Simultaneously visible/animated actors and camera frequency | Determines configuration C's complete-renderer and pose exchange workload | Instrumented original/reference traces across ranked scene/replay states |
| Actual native code, libraries, stacks and BIOS map | Estimated reserves may be too small; ROM/SDRAM code fetches contend | Link maps, reserved-range checks, stack guards and hardware counters |
| Cache and strip consumer correctness/speed | Bounded memory can hide thrashing or invalid partial-resource access | Cache/miss instrumentation, line/brick decode bounds, worst-case redraw deadlines |
| Inventory/holomap/movie/audio/UI and complete save state | Normal scene fits do not cover every game mode or transition | Separate lifetime profiles with mode eviction and fidelity tests |
| Combined cartridge/Mode 1 boot and PAL/NTSC timing | All host models can fit while hardware operation fails | Phase 1 on documented physical combinations; A/B/C benchmark corpus |

## Rendering comparison remains open

Retain **A/B/C**. In C, one SH-2 must finish background repair, camera-dependent transforms, ordering, polygon rasterization, foreground repair and buffer publication while the other performs gameplay/animation. Count pose publication, contention, synchronization and fallback full redraws within the same frame interval. A split that omits a rendering stage from the renderer's budget has not tested C. Keep Sub-68k available for indexed collision data/queries, loading, audio and additional coarse gameplay jobs. [Rendering strategy](RENDERING_STRATEGY.md) defines counters and deadline tests. No CPU placement is fixed before measurements.
