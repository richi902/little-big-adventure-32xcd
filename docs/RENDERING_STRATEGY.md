# Rendering strategy and decision gates

Primary target: a maximum 4 MiB cartridge game with Mega-CD Mode 1 support; no expansion in the diagnostic baseline and optional qualified external RAM thereafter. Keep at least 512 KiB of ROM unused. Pure CD boot is optional. Status: **proposals and derived sizes**. There is no renderer implementation, image-equivalence result or 20–25 FPS measurement in Phase 0.

## First candidate

Start with a single SH-2 software pipeline at 320×224 in the 32X's indexed packed-pixel mode. Keep original color indices where the selected source data permits. A 320×224 8-bit image is 71,680 bytes (70 KiB); its 16-bit equivalent is 143,360 bytes (140 KiB), which exceeds one 128 KiB framebuffer even before the line table. Consequently, full-resolution direct color cannot be budgeted as one complete image per bank. A 256-word line table consumes 512 bytes, so an uncomplicated packed-pixel bank layout needs 72,192 bytes. [Sega 32X Hardware Manual, line table and bitmap modes](https://consolemods.org/wiki/images/e/e9/32X_Hardware_Manual_1994_Sega_text.pdf#page=43).

This favors an indexed experiment, not a final renderer commitment. Establish whether the PS1 scene palettes and effects can be represented with the same fidelity; original source resolution and platform differences require explicit conversion/cropping decisions. Preserve source-coordinate semantics independently of the 320×224 viewport.

## Static isometric backgrounds

An LBA scene's grid/bricks can be decoded into a static background for one camera position. Dynamic actors still require correct ordering against foreground bricks and other actors. A cached flat background alone does not solve occlusion. Preserve the draw-order/depth metadata needed to restore occluders, shadows and moving objects.

Compare three bounded experiments:

| Candidate | Expected benefit | Cost/risk to measure |
|---|---|---|
| Clean background in SDRAM, dirty-rectangle restore into draw buffer | Simple restoration for mostly static camera | 70 KiB cache consumes over one quarter of SDRAM; random read/modify traffic and overlap bookkeeping |
| Restore damaged brick runs from scene pack data | Lower full-screen cache requirement | Decode and occlusion work each frame; packed runs need fast bounded indexing |
| Spare framebuffer area or line-table-assisted reuse | May reduce SDRAM working set | Access timing, wrap/visibility boundaries and legal line-table layout must be tested; the displayed bank is not a free general-purpose work arena |

Initialize both draw buffers to the same background or track damage separately for each buffer. Restoring only the immediately previous frame's actor rectangles is insufficient when buffers alternate. Rebuild or update the cache when camera, scene geometry, palette-dependent effects or script-controlled scenery changes. For scrolling, benchmark incremental strips against a full rebuild; do not assume camera motion is free.

## Character geometry and animation

Preserve integer/fixed-point transformation semantics, original polygon ordering, flat/shaded material behavior and skeletal interpolation as a reference. Use bounded arrays for transformed vertices, primitive records and sort workspace. Reject assets exceeding recorded limits during conversion instead of allocating during drawing. Avoid a full 16-bit Z-buffer: 140 KiB alone cannot fit the proposed SDRAM budget. Compare original order/masks with a small depth representation only if scenes demonstrate a need.

Only after single-CPU image correctness exists should the slave transform a batch of models or rasterize disjoint bands. Immutable input plus one batch completion avoids per-polygon mailbox traffic. Measure cache invalidation, shared SDRAM stalls and framebuffer contention before accepting a second-CPU speedup. Framebuffer read-modify-write often defeats an apparently parallel design.

## Original workload investigation

Static background caching can leave enough SH-2 time for gameplay; this must be measured. Both SH-2s need not render exclusively. Compare configurations **A** (both primarily render, with gameplay explicitly costed on its actual owner), **B** (Master gameplay/animation/transforms; Slave raster/composition) and **C** (one complete renderer; other gameplay/animation) using the [hardware comparison protocol](HARDWARE_ARCHITECTURE.md#sh-2-configuration-comparison). No final configuration is selected.

| Workload question | Evidence now | Required measurement |
|---|---|---|
| Static background reuse | TwinE restores damaged views; Jaguar regenerates rectangles from resident bricks | Cache bytes, hit/rebuild rate and complete restoration time for clean-cache, indexed brick-span and compressed strip/tile alternatives |
| Foreground occlusion/depth | Background flattening loses actor-versus-brick depth; Jaguar's full actor/extra depth integration remains unfinished | Painter ordering of actors/shadows/extras plus clipped foreground runs, maximum overlap and metadata size; compare source images at crossings/doors/ceilings |
| Camera movement frequency | Source has follow/recenter/zone changes; actual PS1 trace frequency is unknown | Stationary-frame share, recenter/scroll events per second, full rebuild versus strip cost, rapid/scripted camera changes and modal return |
| Concurrent animation | Jaguar reports 23 actor records in prison, not a simultaneous animation maximum | Per-scene total/simulated/animated/visible 3D counts, sprites/extras and unique shared model/animation residency, including later spawns |
| Original model complexity | Jaguar reports DOS archive maxima of 304 polygons, 257 vertices and 25 groups; no local remeasurement | Exact PS1 per-body polygon/material/corner/line/sphere counts and per-frame projected/clipped totals, named worst scenes and reachable concurrent states |
| Offline preparation | Host conversion can remove runtime layout/decoding work | Background/occlusion pack sizes, final residency, decoder input/history/output peaks, CPU time saved and camera/geometry variant coverage |

These are separate maxima; the heaviest body, largest actor population and deepest foreground overlap may occur in different scenes. Retain all of them in the [feasibility corpus](FEASIBILITY_GATE.md#corpus-and-demanding-scene-selection). Do not use 23 actors or 304 polygons as a proven PS1 upper bound. Phase 0B now ranks static PS1 populations and resource bytes; simultaneous activity, polygon/material counts and camera traces remain unknown. See [the measured rankings](WORST_CASE_MEMORY_ANALYSIS.md).

Offline generation should compare independently decoded background tiles/scanline runs for reachable camera regions, plus ordered occluder spans keyed by spatial/depth bands. Record dirty bounds for mutable doors, ceiling overlays, palette effects and animated scenery. A single binary foreground mask cannot encode every actor depth. If camera variants are too numerous, generate queryable brick/cell metadata and reconstruct bounded views during accepted loading screens or camera updates. Collision and offscreen simulation still need their own data. Keep generated art local; emit only counts/hashes in research reports.

## Framebuffer bandwidth accounting

**Derived payload arithmetic, not measured bus bandwidth:** a 320×224 indexed image contains 71,680 bytes. Line-table setup, hardware scanout, alignment, bus wait states, code/data fetches, foreground overdraw and actor rasterization are excluded below.

| Operation every rendered frame | At 20 FPS | At 25 FPS |
|---|---:|---:|
| One full-image destination write | 1,433,600 B/s | 1,792,000 B/s |
| Clean-background copy: source read + destination write | 2,867,200 B/s | 3,584,000 B/s |

Dirty restoration nominally scales by the union of affected pixels, but source decompression, repeated foreground/actor writes, overlapping rectangles and bank-specific history add traffic. Instrument actual restored/source bytes, filled pixels, foreground writes, cache misses and frame deadlines. Measure framebuffer reads, sequential writes and read-modify-write with active display, both SH-2s and ingress/audio contention. A 70 KiB clean cache is **not allocated** in the current SDRAM envelope; any such experiment needs an alternative regional budget. Rebuilding both banks after load/camera changes is a separate transient workload. The display reading a bank is not a CPU copy and is not included in the payload table.

Split-screen bands or batches must preserve actor sorting, foreground repair and safe publication of a complete backbuffer. Dirty-list overflow must trigger a bounded full redraw, with its time included in the demanding-scene benchmark; it must never leave trails or write past a queue.

## MD VDP and Mega-CD ASIC options

The MD VDP is useful immediately for a tiny resident diagnostic font, loading progress and menus. Its four 16-color palettes and 64 KiB VRAM mean original 256-color scene layers need palette reduction or decomposition. Tile/sprite priority does not automatically reproduce the isometric ordering of 32X polygons and foreground bricks. Prototype masks and mixed-plane priority with original comparison images before moving scene content to it. [Sega Genesis Software Manual, VDP and palette organization](https://segaretro.org/images/9/95/GenesisSoftwareManual.pdf).

The Mega-CD ASIC handles stamp-map transformations into Word RAM, not arbitrary 3D polygons. Potential experiments include background patches and compatible image rearrangement. Count palette/4bpp conversion, trace vectors, Word RAM ownership, result transfer and final compositing in the timing. A fast ASIC inner operation is useful only when the complete job beats a simpler SH-2 path. It must not delay PCM deadlines or prevent the next CD read. [Sega Mega-CD Hardware Manual, rotation/scaling chapter](https://manuals.plus/m/567c549856ca677c7dea24a9dbb1e961c413d357e078942336ded8bf9e46e83b.pdf).

For background preparation, compare host-precomputed indexed strips loaded directly, Sub-CPU reconstruction, SH-2 reconstruction and ASIC stamp/trace-vector preparation under the same output requirement. Include input staging, stamp packing, palette/layer reconstruction, Word RAM mode/exchange, output expansion and the Main/FIFO bridge. A 4bpp ASIC intermediate may require multiple passes or conversion to preserve the scene palette and depth metadata; reject it if fidelity fails or total latency/peak storage loses to the simpler path. Accepted loading screens remove any need to force ASIC work into every frame. ASIC use remains optional and unmeasured.

## Measurement and image acceptance

Use synthetic checkerboards, polygon fans, overlapping actors and foreground occluders first. Record full frame time including background restore, animation, sorting, synchronization and flips. Separate simulation ticks, rendered frames and newly presented frames. Report median and worst cases with active audio and CD activity. A static empty scene's average FPS is not the game's performance target.

Phase 2 must compare a decoded original static scene against a trusted host render with matching camera and palette, documenting any deliberate viewport difference. Phase 3 adds a representative animated model, shadows and occlusion; require no stale pixels across alternating buffers and a deterministic host screenshot comparison where possible. Phase 4 measures the populated prison scene. Establish performance gates from those measurements; PAL and NTSC require separate presentation captures.


## Phase 0B configuration C: one complete rendering SH-2

Configuration C is plausible enough to benchmark because static background reuse, offline conversion and cartridge reads can remove substantial per-frame preparation. It is not proven by a Jaguar allocation, model count or MHz comparison. One SH-2 would own camera-dependent transforms, lighting, clipping, primitive/actor ordering, background restoration, polygon/line/sphere filling, shadow and foreground repair, and safe backbuffer publication. The other would advance gameplay and animation and publish immutable poses. The Sub-68k remains a candidate for collision, resource management, audio and additional gameplay processing; its final role depends on end-to-end measurements.

The pose/transform boundary must be specified. A pose packet should contain only the actor/camera snapshot, animation interpolation inputs or completed local bone poses, and immutable model handles. If the gameplay SH-2 publishes completed world matrices instead, record that work against gameplay/animation time and include the packet bytes. Neither variant gets to count the same transform work as free. Mutable model data cannot live directly in ROM; retain per-actor pose state separately from shared immutable geometry.

A bounded packet can use double buffering: one producer-owned and one renderer-owned snapshot, with a single ready/completed sequence per frame. For example, 32 actors × 32 bones × 8 bytes of local pose data × 2 snapshots is **16 KiB before actor headers, camera, alignment and queues**. This is a sensitivity example, not a measured scene population or selected packet format. A 36-byte matrix per bone would raise the same example to 72 KiB. Measure packet format and actor/bone counts before assigning SDRAM.

At 25 FPS the complete rendering deadline is 40 ms; at 20 FPS it is 50 ms. Instrument:

| Term | Required counter or timing |
|---|---|
| Restore and camera | Dirty union area per framebuffer bank; row-run/cache misses; full or incremental rebuild time |
| Geometry | Visible actors, vertices, bones, normals, clipped/emitted primitives and pose/transform time |
| Ordering and raster | Sort bytes/time; material and polygon coverage; line/sphere work; filled pixels and foreground overdraw |
| Publication and contention | Pose consumption, cache maintenance, waits, Main/FIFO ingress, simultaneous second-SH-2 traffic and flip deadline |
| Gameplay and Sub services | Simulation/animation completion, collision request latency, CD/decode and audio deadlines; backlog and queue maxima |

The renderer condition is `T_restore + T_transform + T_light_clip_sort + T_raster + T_foreground + T_sync <= frame deadline` under the actual contention schedule. Gameplay and Sub services must independently meet their deadlines with bounded queues; running one stage ahead cannot hide an ever-growing backlog. Isolated timings are diagnostic inputs, not a substituted complete-frame measurement. Recenter, full damage-list overflow, doors, changing palettes and modal return must appear in tail-latency tests alongside steady cameras.

Compare A/B/C using identical recovered scenes, poses, coverage, audio/load activity and image output. Configuration C can remove a cross-CPU raster command stream and simplify scratch ownership; it can also saturate the renderer while the gameplay SH-2 is idle. Configuration B can distribute that work at the cost of commands and joins; A must explicitly pay gameplay/animation on its measured owner. Keep all three until representative demanding-scene timings, regional peaks and image equivalence support a choice. There is currently **no measured one-SH-2 rendering pass or selected CPU assignment**.
