# Jaguar reference investigation

Inspected on 2026-12-10: [vs-sr-dev/jag-lba](https://github.com/vs-sr-dev/jag-lba/tree/fe09ee1507bb91d7eb05a738e20aab83d32e3444), revision `fe09ee1507bb91d7eb05a738e20aab83d32e3444` (2026-11-26). A temporary read-only source clone was inspected; no engine, packer or proprietary resources were imported, compiled or executed. **Source observation**, **upstream report** and **32X proposal** are distinguished below. No Jaguar result is a measurement of this project.

## Implementation status check

The [README](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/README.md) labels its status September 2026. It reports emulator boot/menu/new game, walking and collision in the prison, life/track scripts and initial dialogue; the cell has 23 actors and 31 zones. It says escape is unfinished, actors flicker, menu restoration leaves traces, audio is disconnected, text is a partial English subset, and movies, holomap, inventory models and saves are absent. Packing data for 120 scenes is not complete-game coverage.

That README says the current full-engine build is emulator-only, with an earlier renderer reportedly reaching 7.5 FPS and roughly 8-second scene loads on physical hardware. **This status is stale relative to parts of the inspected tree:** [JAGUAR_PORT.md, changes 13–15](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/engine_c/fork/JAGUAR_PORT.md) records real-Jaguar gameplay failures involving the hover platform and animation blending; [memory_map.py](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/tools/memory_map.py) describes S53 hardware profiling and placing hot code in DRAM. These are newer upstream reports, not locally reproduced runs or proof that the missing features now work. No inspected evidence establishes a finished game or full-engine frame-rate target.

The low-frame-rate platform failure is particularly relevant: a movement step could overshoot a track-point arrival window below about 4.5 FPS. Test delayed frames against original movement/script outcomes; renderer throughput alone cannot establish gameplay fidelity.

## License and resource compatibility check

The [LICENSE](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/LICENSE) contains GPL version 2; README explicitly describes GPL v2.0. [PROVENANCE.md](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/engine_c/fork/PROVENANCE.md) traces the community C engine/assembly translations through PSX-LBA `df25964` and earlier DS/HS work. Treat reuse as requiring a file-level grant/dependency audit; do not infer an or-later grant or compatibility with the proposed GPL-3.0-or-later TwinE donor. The build also names Atari SDK headers; their redistribution is not established by the root license. No code reuse is selected here.

The input is **DOS/GOG LBA1**, with HQR archives in `Common` and text in `CommonClassic`. [hqr_pack.py](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/tools/hqr_pack.py) names `SCENE.HQR`, `BODY.HQR`, `ANIM.HQR`, `FILE3D.HQR`, `LBA_GRI.HQR`, `LBA_BLL.HQR`, `LBA_BRK.HQR` and related archives. This is not a loader for the supplied SLES-00698 `SCENES.BLK`/VAX layout. Shared HQR compression does not establish scene/model/script equivalence. There was no local DOS corpus to reproduce the pack or compare assets. The Jaguar input path does not retire the [PS1 format blocker](PS1_RESOURCE_ANALYSIS.md).

## Cartridge resource layout check

The single layout generator [tools/memory_map.py](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/tools/memory_map.py) defines a 6 MiB cartridge mapped from `0x800000`:

| Cartridge offset | Reserved bytes | Purpose |
|---|---:|---|
| `0x000000` | 8,192 | Boot/header/configuration |
| `0x002000` | 65,536 | Assembly boot/HAL/GPU kernels |
| `0x012000` | 196,608 | C code/constants and initialized-data load image |
| `0x042000` | 6,021,120 | Resource container |

These are reserved capacities, not measured linked sizes. The source now copies selected hot `.text` into `.fast` DRAM at boot; the older documentation's all-code-in-ROM description is no longer exact.

The packer emits `JHQR` version 1: a 16-byte big-endian header with total size and additive payload checksum, 12-byte archive directory records, 8-byte offset/size entry records, relative offsets and four-byte-aligned payloads. Identical stored payloads share offsets. Logical archive IDs and absent slots are retained. The normal compressed build sets an archive LZSS flag; BRICK stays raw because it already contains brick encoding, while other archives generally expand on demand. Text is restricted to slots `{0,1,4,5,6,7}`; sample and MIDI slots are empty. BODY is converted offline into a native-endian, fixed-record **JBD** representation, then recompressed. Consequently the packer introduction's blanket claim of verbatim payloads is historical, not true of every current archive.

Applicable technique: indexed bounded packs, content deduplication, explicit endian/alignment and offline conversion. For CD use, favor contiguous per-scene/subdivision dependency closures over cartridge-style arbitrary reads; duplicating small shared assets may reduce seeks. Replace the additive checksum with the project's validated block CRC/hash contract. A ROM pointer or execute-in-place code has no equivalent on a no-cartridge CD target.

## Memory optimization and resource lifetime check

[hal_mem.c](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/engine_c/hal_mem.c) uses persistent allocations growing upward and room allocations downward, with exhaustion diagnostics. Room reset also clears the decoded-entry cache. [hal_hqr.c](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/engine_c/hal_hqr.c) returns raw entries directly from ROM, or expands compressed entries into the room arena and caches up to 256 entries. `HQR_Expand` can write into a caller-supplied destination. [jag_hqr.c](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/engine_c/port/jag_hqr.c) maps archive names onto that service and replaces the original movable resource pools. `HQM_Free_All` is tied to `ChangeCube`; persistent palette/font/shadow resources use separate copies. [jag_grille.c](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/engine_c/port/jag_grille.c) loads a room after that reset; the first full redraw composes it after the camera is selected.

The fixed DRAM map still reserves 576 KiB for decoded bricks, 384 KiB for its background buffer, 200 KiB for a dense collision grid, 80 KiB for resolved cell records, 12 KiB for one body's work and 32 KiB for a raster job stream. These alone are far above 256 KiB SH-2 SDRAM. A cartridge holding all scene data says nothing about maximum decoded room residency. Scene changes and all-room peaks have not been independently validated here.

Apply the lifetime separation, cache invalidation with arena reset, shared immutable assets, one reusable body workspace and single-source memory map. Use generation-tagged handles, explicit allocation caps and a staged load schedule on 32X-CD. The Jaguar grow-to-meet allocator does not by itself provide conservative per-category bounds, and raw ROM resources would consume transfer/storage space on this target. Its decoder can stop early on malformed input while the wrapper returns a declared length; reproduce the concept with strict consumed/produced-length validation rather than adopting those failure semantics.

## Background and framebuffer check

[scene_bg.c](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/engine_c/scene_bg.c) keeps decoded per-room bricks and painter-ordered resolved cells, with column indices to restrict traversal. It composes backgrounds with the Jaguar blitter; damaged rectangles are regenerated from bricks instead of copied from a second clean screen. Foreground brick repair clips to actor rectangles and selects cells using depth/world position. The same restoration helper serves newly exposed camera bands, preserving painter order. Camera changes use scrolling plus exposed-region redraw where possible.

[jag_video.c](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/engine_c/port/jag_video.c) points `Log` directly at one visible 640×480 indexed background, stored at a 640×592 pitch/extent to accommodate brick overhang. `Flip` and physical copy calls do nothing. [body_draw.c](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/engine_c/body_draw.c) defers erasure until drawing begins to shorten visible holes. The hero can instead use a separately double-buffered Object Processor sprite. This reduces one actor's exposure but is not full-background double buffering; README still reports other actor flicker. Actual actor iteration is over `NbObjets`; [jag_render.c](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/engine_c/port/jag_render.c) still lists full actor/shadow/extra depth integration as unfinished.

Apply spatially indexed restoration and painter-ordered foreground runs to 320×224; compare offline-generated background strips and occlusion metadata with runtime brick regeneration. Retain the 32X's two display banks and damage history for each bank. Jaguar OP layering, blitter formats, 64-bit DRAM assumptions and visible-buffer updates are not portable solutions to 32X composition. Neither a full clean-background allocation nor arbitrary displayed-bank reads are assumed.

## Character rendering and workload check

The [body converter](https://github.com/vs-sr-dev/jag-lba/blob/fe09ee1507bb91d7eb05a738e20aab83d32e3444/tools/body_digest.py) preserves geometry in native-endian fixed-stride vertices, bones/groups, normals, polygons/corners, lines and spheres. It resolves disk-format offsets/indices offline. The runtime shares body work across actors, interpolates poses, transforms/lights/culls/sorts primitives and batches raster jobs for Tom GPU kernels. It also uses actor-local pose snapshots and sort reuse; count their per-actor memory before considering similar caches. A fast GPU fill stage does not mean pose/ordering/metadata reads are cheap.

**Upstream-reported DOS inventory:** `memory_map.py` says all 132 BODY entries were scanned, with maxima of **257 vertices, 261 normals, 304 polygons, 15 corners per polygon and 25 animation groups**. Allocated caps are 320/320/384/16/32 respectively. These maxima need not occur in the same body, polygons are not all triangles, and line/sphere work is additional. These counts were not remeasured locally and do not establish retail PS1 counts. The first room's 23 actors are a scene-record count, not the maximum simultaneous visible or animated 3D population. The full-game maximum remains unknown.

Useful 32X experiments: fixed records in the SH-2 execution byte order, bounded per-body scratch reuse, coarse immutable primitive batches and offline source-pose comparison. Tom GPU, OP sprites, its 8-byte phrase alignment and kernel instruction/data placement must be replaced with measured SH-2/32X designs. Compare all three [CPU configurations](HARDWARE_ARCHITECTURE.md#sh-2-configuration-comparison); no Jaguar timing selects one of them.

## Removal of intermediate buffers check

Direct ROM access removes whole-archive file buffers for raw data. Direct destination expansion can remove a second decoded copy. Room arenas replace compaction pools. Reusing transform/raster work across actors avoids multiplying scratch by actor count. These concepts transfer if CD ingress, decoder history, destination lifetimes and asynchronous consumers are all counted.

The missing screen snapshot is a counterexample: `PERSO.C` still allocates `64 KiB + 500` for `Screen`, while callers expect a 300 KiB snapshot; change 11 in `JAGUAR_PORT.md` explains that copy calls are skipped after heap corruption was found. This is an incomplete stopgap, not a successful buffer elimination. On 32X-CD restore menus/dialogue through validated background/scene redraw or bounded saved rectangles and test every caller. Do not alias a clean background with the composed scene or silently skip required copies. Remove a buffer only after replacing every semantic use, including movies, inventory, holomap, speech and camera changes.

The resulting recommendation is to reuse the measured-workload methodology and lifetime/conversion ideas, while retaining the existing selective TwinE semantic-donor decision. Jaguar does not supply a retail PS1 adapter, a proven 32X renderer, or a full-game feasibility pass.
