# Memory budget

Status: Phase 0B hybrid design envelope, 2026-12-10. KiB means 1,024 bytes. Capacities are hardware facts; every target allocation below is an **estimate** unless explicitly marked measured, not a linked executable or a measured scene. These are separate physical stores with different owners and transfer costs. Their capacities must never be added into an engine heap.

## Physical regions and access constraints

| Physical store | Capacity | Constraint |
|---|---:|---|
| Mega Drive main 68000 work RAM | 64 KiB | Main services, stacks and transfer staging; no direct SH-2 heap |
| Mega-CD Program RAM | 512 KiB | Sub-CPU execution and cold staging; Main CPU access is banked/arbitrated |
| Mega-CD Word RAM | 256 KiB | One owner in 2M mode, or two 128 KiB banks in 1M mode; bank exchange is explicit |
| Mega-CD PCM wave RAM | 64 KiB | Sound-device storage, not general execution memory |
| 32X SDRAM | 256 KiB | Shared by both SH-2s; contention and cache coherence affect useful bandwidth |
| 32X framebuffer 0 | 128 KiB | Display/backbuffer ownership restricts access |
| 32X framebuffer 1 | 128 KiB | Separate bank, not a contiguous 256 KiB rendering surface |
| Mega Drive VRAM | 64 KiB | VDP port/DMA only |
| Mega Drive CRAM | 64 word slots, 128 addressable bytes | Palette words; implemented colour bits are fewer than 16 |
| Mega Drive VSRAM | 40 word slots, 80 addressable bytes | Vertical-scroll words; implemented bits are fewer than 16 |
| 32X palette RAM | 256 words, 512 bytes | Shared palette for both framebuffers |
| Z80 RAM | 8 KiB | Optional sound/control program; bus access must be coordinated |
| Mega-CD internal backup RAM | 8 KiB | Battery-backed BIOS filesystem; available save payload is smaller and depends on other files |
| Mega-CD CDC buffer | 16 KiB | Device-managed sector ring, not an application allocation arena |
| Each SH-2 internal cache | 4 KiB | Cache, not additional persistent heap; cache-RAM experiments would trade away caching |

Hardware sources: [32X hardware manual, memory map and video chapters](https://consolemods.org/wiki/images/e/e9/32X_Hardware_Manual_1994_Sega_text.pdf); [Mega-CD manual, mapping, PCM and backup-RAM sections](https://www.megadrive.org/elbarto/megacd/Official%20Sega%20CD%20Manual/segacd_toc.html); [Genesis software manual, terminology and VDP structure](https://nemesis.hacking-cult.org/MegaDrive/Documentation/GenesisSoftwareManual.pdf); [Mega Drive hardware reference](https://md.railgun.works/index.php?title=Mega_Drive). ROMs, device FIFOs and register windows are not counted as writable application RAM. Address mirrors and overwrite windows do not add physical storage.

## Hybrid planning caps and estimated baselines

The primary target is cartridge boot with simultaneous 32X and Mega-CD Mode 1. No-expansion remains the diagnostic baseline; optional external RAM requires separate qualification. These caps replace the earlier full-capacity regional tables. Pure CD boot needs a separate optional proof.

| Region | Physical capacity | Maximum used | Minimum outside planned use |
|---|---:|---:|---:|
| Cartridge ROM | 4,096 KiB | 3,584 KiB | 512 KiB |
| Both SH-2s' SDRAM | 256 KiB | 192 KiB | 64 KiB |
| Sub Program RAM | 512 KiB | 384 KiB | 128 KiB |
| Word RAM | 256 KiB | 192 KiB | 64 KiB |
| Main RAM | 64 KiB | 48 KiB | 16 KiB |

[The executable profiles](../configs/scene_memory_raw.json) and [bounded alternative](../configs/scene_memory_bounded.json) are the single source for the host simulation. They include the following baseline allocations before scene resources:

| Region | Baseline components | Evidence |
|---|---|---|
| SH-2 | 64 KiB hot code/constants, 12 KiB both stacks, 4 KiB canonical state, 16 KiB actor runtime, 12 KiB body workspace, 8 KiB raster/sort queues | All estimates; no linked target code or dynamic workload trace |
| Sub | 64 KiB code/constants, 32 KiB BIOS reservation, 8 KiB stacks, 16 KiB scheduler/handles/query state, 32 KiB audio read-ahead, 23,847-byte active dialogue bank | Dialogue pair measured from TEXT[64/65]; other quantities are estimates |
| Word | Two 80 KiB queued payload allocations plus two 4 KiB descriptor allocations | Estimated 168 KiB steady; one 8 KiB transfer raises total to 176 KiB. Per-bank allocation/ownership must also fit 128 KiB in 1M mode |
| Main | 16 KiB code/constants, 4 KiB stack, 8 KiB I/O/save staging, 4 KiB mailboxes/diagnostics | Estimated 32 KiB steady, 40 KiB with ingress |

The bounded profile additionally reserves an 8 KiB SH-2 sprite ingress/draw strip and caps animation cache at 32 KiB SH-2, uncovered brick cache at 16 KiB SH-2, sprite cold cache at 32 KiB Sub and streaming sample cache at 32 KiB Sub. It retains compact source grids/libraries in Sub RAM rather than expanding a 200 KiB grid. Every load overlaps final/cache destinations with up to 8 KiB compressed input, 32 KiB zlib history, 8 KiB decoder-state/scratch estimate, up to 8 KiB decoder output, Word/Main staging and all baselines. Source HQR2 history is 4 KiB; the zlib comparison must not borrow that smaller bound.

These are modeled capacities, not measured workload peaks or final assignments. Raw ROM models/bricks may bypass RAM only under the explicit SH-2 immutable-consumer experiment. Sub-68k cannot directly use cartridge pointers; its data requires a transfer/copy or a different consumer. Source body size does not establish transform workspace size. The 68 actor records in scene 40 do not prove that the provisional 16 KiB actor-state allocation covers every runtime/spawn state.

See [scene memory analysis](SCENE_MEMORY_ANALYSIS.md) for all 119 scenes, regional steady/peak results, whole-scene eviction and unresolved target allocations. A linked executable or additional modal path must replace/revise the estimates before the feasibility gate can pass. Neither a full clean background nor a full-screen depth buffer is allocated in SDRAM.

## Framebuffers and background caches

The manual specifies a 256-word (512-byte) line table in each bank. Arithmetic for independent 320 × 224 image lines:

| Candidate | Pixels | Line table | Total per bank | Result |
|---|---:|---:|---:|---|
| 8-bit indexed | 71,680 B | 512 B | 72,192 B = 70.5 KiB | Fits; 58,880 B = 57.5 KiB remain |
| 16-bit direct colour | 143,360 B | 512 B | 143,872 B = 140.5 KiB | Exceeds 128 KiB by 12,800 B |

Consequently, a conventional full-resolution direct-colour double buffer is unavailable. Shared/repeated scanlines or compressed modes change the representation and need independent visual and timing evidence. The first experiment should use indexed pixels, without making that a permanent renderer decision.

Each bank's 70.5 KiB image allocation already contains its current background and actors. It is not a clean reusable background cache. A separate clean 320 × 224 indexed background would cost another 70 KiB, and does not fit the 57.5 KiB spare region of either bank alone. Do not assume that reading the displayed bank is unrestricted. Candidate alternatives are dirty-rectangle restoration from compact scene data, compressed clean backgrounds, or a cache that displaces SDRAM assets. Offscreen framebuffer bytes are unallocated until access, persistence across swaps and bandwidth are measured. No additional cache is claimed in this budget.

| Other store | Estimated use | Margin / constraint |
|---|---|---|
| Mega Drive VRAM, 64 KiB | 40 KiB tile/font patterns; 12 KiB plane/window tables; 1 KiB sprite table reservation; 1 KiB horizontal-scroll table reservation | 10 KiB spare; final addresses must obey VDP alignment and table-size rules |
| Mega Drive CRAM | 64 palette-word slots | UI palettes planned within hardware slots |
| Mega Drive VSRAM | 40 scroll-word slots | No application heap |
| 32X palette | 256 palette words | Offline conversion must preserve scene/actor/text colour requirements |
| PCM RAM, 64 KiB | 20 KiB resident effects; 32 KiB speech double buffer; 4 KiB loops; 4 KiB markers/guards | 4 KiB spare; actual wave encoding and loop terminators reduce useful payload |
| Z80 RAM, 8 KiB | 4 KiB optional program; 0.5 KiB stack; 0.5 KiB queue | 3 KiB spare; initial diagnostics can leave Z80 parked |
| Backup RAM, 8 KiB | Goal ≤2 KiB serialized save payload, optional second journal copy | Filesystem overhead and existing saves must be queried; two copies are not guaranteed to fit |

At 22,050 one-byte samples/s mono, a 16 KiB speech buffer holds about 0.743 s. That is a sizing example, not an audio-quality or seek-latency guarantee. Original voice/music encodings must be decoded or converted offline.

## Bounded allocation and streaming plan

1. Build per-scene dependency closures offline: grids, bricks, script blobs, model variants, animation keys, dialogue IDs and audio references. Record stored, decoded and resident sizes separately.
2. Keep a compact directory and read-ahead services in Program RAM. Emit contiguous scene packs with a version, endian declaration, bounded counts, alignment, decompressed-length limits and checksums.
3. Keep hot SH-2 code resident; evaluate overlays only after map files prove their need. Code overlays require an explicit call/lifetime protocol and instruction-cache handling.
4. Use fixed pools for entities and resource handles, scene arenas reset at transitions, and scratch arenas with named non-overlapping lifetimes. Reject malformed or oversized resources before writing destinations.
5. Budget the worst transition, not just steady state. Loading screens are accepted at room/building/scene boundaries: unload the old scene before admitting the next scene's bulk resources and preserve canonical player/quest/re-entry state separately. The 4 KiB canonical-state allowance is an explicit provisional cap, not a measured save/state size. Main RAM save staging is a separate allocation. Persistent state must contain no scene-resource pointers.
6. Measure high-water marks and stack canaries on both PAL and NTSC hardware. Linker sections must assert regional ends; pack validation must assert every resident cap. Replace estimates with all-scene maxima and documented reserve before Phase 4 gameplay integration, through the [mandatory feasibility gate](FEASIBILITY_GATE.md), rather than postponing full-game fit to Phase 6.

For every load stage, count resident code/state, compressed input chunks, decompressed output, decoder backreference history, temporary conversion/mask building, stacks, queues, audio, padding and guards **in their actual physical regions**. Report the maximum live allocation at each stage, including initial load, camera rebuilds, body/animation changes, subdivision transitions, retry and publication. Reuse scratch or decode directly to the final destination only with a proven lifetime schedule; no extra whole decoded copy is implicit. Region reserves above remain acceptance targets until a measured budget revision is recorded. Smaller independently loadable scene subdivisions are preferred over unbounded working sets, with offscreen gameplay dependencies retained.

Open measurements: executable text/data sizes; actual visible scene/brick/model working sets and dialogue conversion/runtime semantics; actual BIOS-reserved ranges; renderer scratch and occlusion representation; save serialization size; ingress throughput during sound playback. The full-game/no-extra-RAM objective remains unproven until these gates pass.

## Phase 1 linked diagnostics and optional expansion

Diagnostic linker maps enforce the same regional planning caps. Actual linked sizes and explicit arenas are in [Phase 1](PHASE_1_REPORT.md), separate from the above estimated future engine baselines. [Six external profiles](EXTERNAL_RAM_INTERFACE.md) preserve these separate physical limits and complete eviction. The 7 MiB simulation reserves only 1 MiB for cartridge boot/code, never a coexisting 4 MiB immutable ROM. No-expansion is still the target executable default.
