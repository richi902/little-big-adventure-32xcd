# Rendering strategy and decision gates

Status: **proposals and derived sizes**. There is no renderer implementation, image-equivalence result or 20–25 FPS measurement in Phase 0.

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

## MD VDP and Mega-CD ASIC options

The MD VDP is useful immediately for a tiny resident diagnostic font, loading progress and menus. Its four 16-color palettes and 64 KiB VRAM mean original 256-color scene layers need palette reduction or decomposition. Tile/sprite priority does not automatically reproduce the isometric ordering of 32X polygons and foreground bricks. Prototype masks and mixed-plane priority with original comparison images before moving scene content to it. [Sega Genesis Software Manual, VDP and palette organization](https://segaretro.org/images/9/95/GenesisSoftwareManual.pdf).

The Mega-CD ASIC handles stamp-map transformations into Word RAM, not arbitrary 3D polygons. Potential experiments include background patches and compatible image rearrangement. Count palette/4bpp conversion, trace vectors, Word RAM ownership, result transfer and final compositing in the timing. A fast ASIC inner operation is useful only when the complete job beats a simpler SH-2 path. It must not delay PCM deadlines or prevent the next CD read. [Sega Mega-CD Hardware Manual, rotation/scaling chapter](https://manuals.plus/m/567c549856ca677c7dea24a9dbb1e961c413d357e078942336ded8bf9e46e83b.pdf).

## Measurement and image acceptance

Use synthetic checkerboards, polygon fans, overlapping actors and foreground occluders first. Record full frame time including background restore, animation, sorting, synchronization and flips. Separate simulation ticks, rendered frames and newly presented frames. Report median and worst cases with active audio and CD activity. A static empty scene's average FPS is not the game's performance target.

Phase 2 must compare a decoded original static scene against a trusted host render with matching camera and palette, documenting any deliberate viewport difference. Phase 3 adds a representative animated model, shadows and occlusion; require no stale pixels across alternating buffers and a deterministic host screenshot comparison where possible. Phase 4 measures the populated prison scene. Establish performance gates from those measurements; PAL and NTSC require separate presentation captures.
