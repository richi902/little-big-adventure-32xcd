# Phase 0 report

Historical policy note: Phase 1 supersedes the earlier prohibition on cartridge RAM. Optional external RAM is supported after qualification, disabled by default; the data and test results below are preserved. See [Phase 1](PHASE_1_REPORT.md).

Completed research/setup date: 2026-12-10. **Historical Phase 0 baseline:** current format recovery, tools, results and remaining unknowns are in [Phase 0B](PHASE_0B_REPORT.md). The primary architecture is now [32X cartridge + Mega-CD Mode 1](HYBRID_ARCHITECTURE.md), with 4 MiB cartridge maximum, 3,584 KiB used maximum and no extra RAM cartridge. Pure CD boot is optional. Historical resource and allocation observations below are retained as the earlier evidence boundary, not current format status or planning caps.

## Additional architecture decisions, 2026-12-10

Room/building/scene loading screens are explicitly accepted. Default to bounded foreground loading, complete eviction of scene-local resources before the next bulk load, and separately reserved canonical gameplay/re-entry state. Investigate smaller independently loadable subdivisions while retaining offscreen simulation dependencies. Background streaming requires a concrete gameplay-fidelity justification.

The added [Jaguar investigation](JAGUAR_REFERENCE.md) pins a sixth source repository at `fe09ee1507bb91d7eb05a738e20aab83d32e3444` and checks implementation status, GPL v2 notices, DOS/GOG input, cartridge packing, room arenas, background/character/framebuffer paths and intermediate-buffer removal. Its September README is stale relative to later hardware-diagnostic source notes. It remains incomplete; cartridge packing of 120 scenes and upstream-reported DOS body maxima do not prove retail PS1 compatibility or 32X-CD feasibility. No upstream code or assets were imported or executed.

The renderer/CPU decision now explicitly compares A (both SH-2s primarily render), B (Master gameplay/animation/transforms; Slave raster/composition) and C (one renderer; other gameplay/animation), including the actual gameplay owner's cost. Static caching, dirty restoration, foreground ordering, camera frequency, concurrent actors, original model complexity, framebuffer traffic, offline preparation and optional ASIC work have named evidence requirements in the [rendering strategy](RENDERING_STRATEGY.md).

**New mandatory gate: before Phase 4 gameplay integration, demonstrate demanding original-scene coverage and regional steady/load/decompression peaks, with measured reserve and A/B/C hardware evidence. The gate is NOT PASSED.** At that baseline, PS1 scene/model/script formats and maxima were unknown and the unclassified `SCENES.BLK` suffix prevented a complete assessment. Phase 0B supersedes that structural status; semantic and hardware gates remain open. See [the gate and current pass/fail record](FEASIBILITY_GATE.md). Diagnostic, conversion and isolated rendering spikes may gather evidence. This replaces any earlier implication that full-game memory proof can wait until Phase 6.

Follow-up validation: all 15 existing synthetic tests passed; local Markdown destinations/anchors, source-lock JSON, regional allocation totals and framebuffer-traffic arithmetic checked successfully. This was a documentation/source-research change; no native implementation, emulator run or physical hardware measurement was added.

## Verified findings

* Inspected five upstream repositories at immutable revisions and the architecture site. No upstream engine was compiled or run. Official/community code retains DOS/386/platform assumptions; standalone twin-e is smaller C but incomplete; current TwinE provides broader LBA1 behavior with extensive framework/allocator dependencies. The new psx-lba project uses DOS data and emulator-scoped measurements, not the retail PS1 engine/data path. [Evidence and source pins](UPSTREAM_ANALYSIS.md).
* The local user input is an SLES-00698 PS1 disc layout: one Mode 2/2352 data track and 26 audio tracks. All BIN/CUE SHA-256 values are recorded. ISO9660 enumerates 98 files; all 26 pseudo-WAV extents match CDDA program areas. Exact pressing/revision authentication is unresolved. [Disc evidence](PS1_RESOURCE_ANALYSIS.md).
* Eight HQR/IDX containers have 223 primary entries, totaling 2,395,404 decoded bytes. All primary entries decode with bounded mode 0/1/2 handling. EOF sentinels and CREDITS table padding are handled. All 70 dialogue ID/offset pairs validate structurally; English/German text ordering is strongly corroborated and separate voice banks exist. This does not establish full gameplay/audio compatibility.
* `SCENES.BLK` is 43,655,168 bytes. Its opening table locates 47 sample-like blocks; 43,414,128 following bytes remain unclassified. Scene/model/animation/script extraction remains the primary retail-data blocker. No DOS media was present for byte comparison.
* Original upstream grid storage alone is 200 KiB; a 640×480 8bpp image is 300 KiB. At target resolution, 8bpp plus the line table uses 70.5 KiB per framebuffer; full unique-line 16bpp needs 140.5 KiB and exceeds each 128 KiB bank. [Memory evidence](MEMORY_BUDGET.md).
* Neighboring GTA/SOM projects were inspected read-only. Their timeout, ownership, CRC and diagnostic patterns are useful; SOM documents a narrowly scoped prior physical Mega-CD result and an emulator-missed VDP fault. No SH-2 CHCR/DMAOR implementation was found there, and no LBA/32X-CD hardware result follows. Existing SOM edits were preserved. [Local source/report evidence](HARDWARE_ARCHITECTURE.md).

## Recommended source base

Select **ScummVM TwinE LBA1 core as a selective semantic/parser donor**, replacing desktop services, allocation patterns and data representations. Use original/community code as fidelity references and twin-e/psx-lba for comparison. This favors complete-game behavior and endian-safe parsing over the source's official status or short-term build simplicity.

This recommendation is conditional on a file-level GPL-3.0-or-later integration decision, linked code size and measured working sets. GPL-v2-only material must not be mixed into it without a compatible grant. No upstream engine source was imported, and no project-wide license was chosen. [Licensing policy](LICENSE_AND_ASSET_POLICY.md).

## PS1 resource compatibility

**Partially established:** HQR primary compression and DOS-style dialogue ID/offset structure. **Unresolved:** retail scene directory and contents, model/bone/animation formats, script opcodes, collision/brick layouts, voice IDX units, modified sample codec/header interpretation, cue/loop mapping, movie conversion and save compatibility. Full PS1 input support is not implemented. Conversion is required for bounded target packing and hardware audio/video even where semantics can be shared. DOS remains an optional later input adapter, not an unannounced replacement for the user's preferred PS1 input.

## Memory estimate and major risks

The [regional budget](MEMORY_BUDGET.md) allocates separate hypothetical envelopes: Main work RAM 64 KiB, Sub Program RAM 512 KiB, Word RAM 256 KiB, PCM RAM 64 KiB, SH-2 SDRAM 256 KiB, framebuffer banks 128 KiB each and MD VRAM 64 KiB, with smaller palette/scroll/Z80/backup stores separately listed. These are allocation caps, not measured requirements or a unified pool.

The revised SH-2 envelope proposes 80 KiB code/constants, 12 KiB stacks, 4 KiB canonical gameplay/re-entry state, 12 KiB entities, 20 KiB scripts, 16 KiB compact collision/geometry, 24 KiB visible bricks, 32 KiB model/transform data, 16 KiB animation, 16 KiB scratch, 8 KiB ingress/control and 16 KiB margin. The new state allowance is provisional and comes from the previous 20 KiB margin. An original dense 200 KiB grid cannot fit that layout. A separate 70 KiB clean background also does not fit the current envelope without reducing other allocations or changing restoration strategy. `GAME.HQR`'s largest decoded entry is 327,998 bytes: it cannot be loaded whole into SH-2 SDRAM.

Major risks: retail format recovery; all-scene code/data/transition peaks; SH-2 raster cost and shared-memory contention; CD-to-SH-2 bridge cost and ownership correctness; single-drive CDDA/data scheduling; behavior-preserving timing across PAL/NTSC; complete script/holomap/gameplay coverage; source and bootstrap provenance. None is retired by host parser tests.

## Recommended Phase 1

Build a synthetic, provenance-audited 32X cartridge bootstrap and Mega-CD Mode 1 diagnostic harness; verify simultaneous operation of both add-ons. Establish Main/Sub and both SH-2 heartbeats, region/timer calibration, 320×224 indexed display, memory guards and a resident failure screen. First validate 2M Word RAM transfers through CDC→Word RAM→Main FIFO→SH-2 DMA with exact lengths/CRC/cache policy; compare polling/DMA and 1M banking only after a stable baseline. Record CHCR/DMAOR and every ownership/timeout transition. Run audio-load and contention experiments before choosing processor ownership.

The [roadmap](IMPLEMENTATION_ROADMAP.md) defines independent Phases 1–8, mandatory pre-gameplay Phase 3F, and explicit procedures: repeated cartridge cold/reset boot with simultaneous 32X + Mega-CD Mode 1 operation on PAL and NTSC, 10,000 bank exchanges and ≥64 MiB verified traffic, injected failures, measured throughput, soak tests, later image/pose/script comparisons, English/German playthroughs and BRAM power-cycle tests. No Phase 1 code was begun here.

## Deliverables and open-question audit

| Requested area | Phase 0 result | Remaining evidence |
|---|---|---|
| Upstream availability/license/dependencies and all listed systems | Source analysis documented and pinned | Runtime fidelity traces; per-file import audit; target link map |
| Original disc identity/checksums/filesystem | Read-only inventory and full hashes | Exact revision/authenticity match |
| Resource sizes and compression | All files listed, primary HQR sizes/hashes measured | SCENES suffix and media decoded sizes unknown |
| PS1/DOS and EN/DE comparison | Shared coding/text structure identified; languages inventoried | No local DOS corpus; complete semantics/audio conversion |
| CPU/hardware allocation | Provisional matrix and benchmark plan | No physical LBA tests; all costs unmeasured |
| Memory | Separate physical regional budgets, hard overflow examples | All-scene pack and executable maxima |
| Local project references | Source/report findings with revisions; no modifications | Permission before code copying; SH-2-specific diagnostics |
| Clean structure and asset policy | Directories, exclusions, host tools, source pins | Future converter/bootstrap/image builder |
| Apple Silicon build tools | PATH probe, pinned Marsdev candidate and reproduction gates | SH-2 compiler absent from PATH; complete toolchain not built |
| Required documentation/roadmap | All requested documents plus setup and inventories | Replace estimates with measurements in later phases |

Open questions are documented outcomes of Phase 0, not claims that those formats or hardware paths are solved. They do not prevent synthetic Phase 1 diagnostics. No hardware/device access, BIOS acquisition, image publication or repository push was performed.

## Validation and commit

* `make test`: **15 synthetic host tests passed**. Covers CUE hashes/indexes/path rejection, raw Mode 1/2 and Form 2 refusal, ISO records/CDDA alias matching, HQR sentinels/padding/modes/overlapping backreferences/malformed bounds, text tables and sample-table boundaries. No game bytes are test fixtures.
* `make inventory`: **27 tracks, 98 file records, 223 primary HQR entries and 70 text-bank pairs** inspected. Unsupported media/suffixes retain explicit limitations.
* Reproducibility: repeated inventory compared byte-for-byte against the committed metadata snapshot; same input produced identical JSON.
* Tool availability probe completed; no console compilation or upstream gameplay run was attempted.
* Git exclusions and staged content inspected: original media, BIOS, build/dist output and extraction paths excluded; committed inventory contains metadata only. Documentation relative links checked.
* Real-hardware and emulator tests: **not run**. FPS, bandwidth, game completeness and hardware compatibility remain unverified.

The Phase 0 commit is reported in the completion message; obtain it locally with `git log -1 --format=%H`. Keeping a commit's own SHA inside its tree would be self-referential. No remote push is part of this phase.
