# Memory budget

Status: Phase 0 design envelope, 2026-12-10. KiB means 1,024 bytes. Capacities are hardware facts; every allocation below is an **estimate**, not a linked executable or a measured scene. These are separate physical stores with different owners and transfer costs. Their capacities must never be added into an engine heap.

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

## Initial regional envelopes

These are caps for an early representative scene, not proof that the full game fits. A pack that exceeds a cap must fail the host build until its working set, conversion or layout changes. Do not silently spill into another CPU's store.

| Main 68000 work RAM use | KiB |
|---|---:|
| Main executable and resident constants | 24 |
| Stack and interrupt reserve | 4 |
| Input, service and save state | 8 |
| Transfer staging | 16 |
| Diagnostic log and mailboxes | 4 |
| Unallocated margin | 8 |
| **Total** | **64** |

| Mega-CD Program RAM use | KiB |
|---|---:|
| Sub executable and constants | 64 |
| BIOS/system reservation, provisional pending linker/BIOS map | 32 |
| Stack and interrupt reserve | 8 |
| Resource index, scheduler and handles | 16 |
| Compressed input staging | 64 |
| Cold bricks, grids and scene geometry staging | 128 |
| Cold model staging | 64 |
| Cold animation staging | 48 |
| Audio read-ahead | 32 |
| Unallocated margin | 56 |
| **Total** | **512** |

The BIOS reservation is an estimate, not permission to overwrite the lower system area or resident BIOS state. Phase 1 must replace it with an explicit reserved-range map. Cold assets above must be transferred before SH-2 use; this layout does not give SH-2s direct low-cost access to them.

| Word RAM use in proposed 1M transfer mode | KiB |
|---|---:|
| Bank A payload / descriptors / alignment and guard reserve | 112 / 4 / 12 |
| Bank B payload / descriptors / alignment and guard reserve | 112 / 4 / 12 |
| **Total** | **256** |

The two payloads permit producer/consumer overlap only after ownership is acknowledged. A 2M or ASIC experiment is an alternative use of this same store, not an additional 256 KiB. No persistent engine object may retain a pointer into an exchanged bank.

| 32X SDRAM use | KiB |
|---|---:|
| Hot executable and constants, both SH-2s combined | 80 |
| Both stacks, interrupt state and guard reserve | 12 |
| Persistent canonical player/quest/re-entry state, provisional cap | 4 |
| Entity state and collision bookkeeping | 12 |
| Scene scripts and interpreter state | 20 |
| Decoded collision grid and local scene geometry | 16 |
| Visible brick set / draw descriptors | 24 |
| Active models and transformed vertices | 32 |
| Active animation keys and pose state | 16 |
| Bounded decompression / sorting / raster scratch | 16 |
| Command queues, resource handles and transfer ingress | 8 |
| Unallocated margin | 16 |
| **Total** | **256** |

This is the principal feasibility bottleneck. An 80 KiB executable cap is aggressive and unverified. The grid cap assumes a converted sparse/local representation; it does not promise that an original full dense grid fits. The inspected TwinE expanded grid uses 64 × 25 × 64 cells × 2 bytes = 204,800 bytes (200 KiB), leaving only 56 KiB of SDRAM before code, stacks or actors. Therefore retaining that original dense representation would break this proposed allocation; a measured sparse/compressed or partitioned representation is a prerequisite. See [upstream analysis](UPSTREAM_ANALYSIS.md) for the pinned definition. The 16 KiB scratch cap requires non-overlapping decompression and rendering lifetimes, or separate sub-arenas within that cap. A full-screen 8-bit depth map consumes 70 KiB, and a 16-bit depth map 140 KiB: neither is included. Per-frame `malloc` and unbounded C++ containers are incompatible with this envelope.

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
5. Budget the worst transition, not just steady state. Loading screens are accepted at room/building/scene boundaries: unload the old scene before admitting the next scene's bulk resources and preserve canonical player/quest/re-entry state separately. The new 4 KiB allowance comes from the previous 20 KiB margin; it is an explicit provisional cap, not a measured save/state size. Main RAM save staging is a separate allocation. Persistent state must contain no scene-resource pointers.
6. Measure high-water marks and stack canaries on both PAL and NTSC hardware. Linker sections must assert regional ends; pack validation must assert every resident cap. Replace estimates with all-scene maxima and documented reserve before Phase 4 gameplay integration, through the [mandatory feasibility gate](FEASIBILITY_GATE.md), rather than postponing full-game fit to Phase 6.

For every load stage, count resident code/state, compressed input chunks, decompressed output, decoder backreference history, temporary conversion/mask building, stacks, queues, audio, padding and guards **in their actual physical regions**. Report the maximum live allocation at each stage, including initial load, camera rebuilds, body/animation changes, subdivision transitions, retry and publication. Reuse scratch or decode directly to the final destination only with a proven lifetime schedule; no extra whole decoded copy is implicit. Region reserves above remain acceptance targets until a measured budget revision is recorded. Smaller independently loadable scene subdivisions are preferred over unbounded working sets, with offscreen gameplay dependencies retained.

Open measurements: executable text/data sizes; largest scene/brick/model working sets; German/English dialogue-bank sizes; actual BIOS-reserved ranges; renderer scratch and occlusion representation; save serialization size; ingress throughput during sound playback. The full-game/no-extra-RAM objective remains unproven until these gates pass.
