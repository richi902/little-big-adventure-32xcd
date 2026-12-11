# Phase 0B — Hybrid cartridge/CD feasibility report

Historical policy note: Phase 1 supersedes the earlier prohibition on cartridge RAM. Optional external RAM is supported after qualification, disabled by default; the data and test results below are preserved. See [Phase 1](PHASE_1_REPORT.md).

Completed host analysis: 2026-12-10, continuing from `eba9219ee7c11ec605e0b578401214053de528d0`. **The requested host tools and resource/packing/lifetime investigation are implemented. Full-game/native feasibility remains unproven; no gameplay implementation was started.**

## Architecture decision

The primary target is a **32X cartridge game with Mega-CD Mode 1**, at most **4 MiB physical ROM / 3,584 KiB used**, with at least **512 KiB reserved**. No additional RAM cartridge is allowed. Original resources are user supplied. Room/building/scene loading screens and complete scene eviction are accepted. Pure CD boot is secondary. Current documentation and Phase 1 now use this architecture; the Phase 0 report is explicitly historical. See [hybrid architecture](HYBRID_ARCHITECTURE.md).

## Measured findings

* Recovered the external SCENES.BLK directory in `GAME.HQR[10]`: **119 scene rows, nine sections per row; all 1,071 extents/decodes validated**. The first 47 samples belong to scene 0. Container alignment accounts for all 43,655,168 bytes.
* Recovered individual sample slots, brick pixels/libraries, model/animation tables, compact grids/overlays, FIX mappings and SCX actor/zone/point/script boundaries. All scenes parse. Inventory's nested envelope yields **28 bodies**. Scene data contains **132 distinct body payloads and 508 animation payloads**.
* Created a metadata-only inventory of **18,591 distinct category/content records**, original local slot maps and scene-scoped dependency edges. Identical pixels/resources are deduplicated without changing local ID relationships.
* Implemented and compared **nine 2/3/4 MiB layouts** (direct/compressed/mixed), including code reservation, index costs and alignment. The mixed 4 MiB layout uses **3,670,016 bytes** and preserves the full 512 KiB future reserve. Engine reservation is an estimate, not measured code.
* Built **119 independent host scene packs**, reopened each and compared every recovered payload. Packs contain the full scene-local union and require no surviving previous scene. Payloads remain under ignored build output.
* Implemented resource lifetimes and complete eviction traces. Full raw/ROM-only residency fails the regional planning caps. A bounded candidate calculates **187,276 bytes SH-2, 388,398 bytes Sub, 180,224 bytes Word and 40,960 bytes Main peak**, under the specified used caps **with the current estimates**.
* Ranked demanding scenes for distinct dimensions: 68 actors in scene 40, 38 local models in scene 12, 171 animations in scene 42, 5,181 script bytes in scene 13, 648 bricks in scene 117, and 9,824 nonempty grid cells in scene 8. These are static counts, not frame workload maxima.

[PS1 resource recovery](PS1_RESOURCE_ANALYSIS.md) records executable addresses and format validation. [ROM budget](ROM_RESOURCE_BUDGET.md), [scene lifetime analysis](SCENE_MEMORY_ANALYSIS.md) and [worst-case rankings](WORST_CASE_MEMORY_ANALYSIS.md) contain the detailed results.

## Estimates and unknowns — gate status

The 256 KiB ROM engine reservation, native hot code, stacks, persistent/actor state, render scratch, BIOS reservation, cache capacities and decoder state remain estimates. Zlib compression is a host storage comparison; target decoding, endian conversion and ROM/bridge bandwidth are unmeasured. The bounded model supports investigating the hybrid design, **not declaring that the game fits or runs at 20–25 FPS**.

Scenes **4 and 118** retain 14 distinct unresolved overlay-cell references each. Full script/relocation semantics, dynamic dependency/actor activity, model geometry/animation semantics, sprite/audio details, all modal paths and native renderer workspaces remain unknown. A legally supplied DOS/GOG classic corpus would improve cross-edition semantic comparisons; none was locally available, and PS1 support was not replaced or abandoned. No game purchase/download was performed.

Configuration **C** (one complete SH-2 renderer, the other gameplay/animation) remains an explicit experiment alongside A/B. Sub-68k remains available for collision data/queries, resource management, audio and additional gameplay. The [Jaguar memory comparison](JAGUAR_REFERENCE.md) replaces capacities with bounded alternatives and distinguishes source reports from PS1 measurements. No permanent CPU assignment is selected. **The mandatory feasibility gate is NOT PASSED.**

## Delivered tools and metadata

| Deliverable | Location |
|---|---|
| Retail section/asset recovery and static evidence | [ps1_resources.py](../tools/ps1_resources.py), [ps1_scene.py](../tools/ps1_scene.py) |
| Cartridge layout policy/dedup/alignment simulator | [cartridge_pack.py](../tools/cartridge_pack.py) |
| Independent scene pack writer/reader and lifetime simulator | [scene_memory.py](../tools/scene_memory.py) |
| End-to-end corpus analysis | [phase0b.py](../tools/phase0b.py), `make phase0b` |
| Machine-readable resource inventory | [phase0b-resource-inventory.json](research/phase0b-resource-inventory.json) |
| Counts, rankings, provenance and code signature | [phase0b-summary.json](research/phase0b-summary.json) |
| ROM comparison | [phase0b-packing-summary.json](research/phase0b-packing-summary.json) |
| Pack identities and integrity result | [phase0b-scene-packs.json](research/phase0b-scene-packs.json) |
| Regional steady/peak results | [raw](research/phase0b-memory-raw.json), [ROM](research/phase0b-memory-rom.json), [bounded](research/phase0b-memory-bounded.json) |

## Reproduction and validation

Python 3.10+ standard library, Git and Make suffice for every shipped analysis tool. Original CUE/BIN siblings stay under ignored `original/`. The supplied disc/executable hashes identify this supported input; authenticity/revision provenance is not asserted. `phase0b.py` currently locates the single `Track 01` BIN, validates its ISO and the known SLES-00698 loader instruction signature, and fails rather than guessing another revision.

```sh
make test
make inventory
make phase0b
make packing
make memory
make toolchain
```

`phase0b.py --output-dir build/repeat --write-scene-packs` reproduces the full analysis into a second directory. Comparison of two independent output directories passed: **131 metadata/trace/pack files were byte-identical**, including all 119 scene packs. Python/zlib versions and tool SHA-256s are retained in the resource inventory; compression equality requires the same zlib implementation/version. Metadata reports contain no absolute host paths/timestamps. Full selected ROM offsets and lifetime event traces are local build outputs; committed summaries retain deterministic counts/hashes.

Validation: **55 synthetic host tests pass**, covering the original disc/HQR reader plus scene directories, padding/empty slots, atlas normalization, local references, scripts/relocations, malformed bounds, packing priorities/reserve costs, dependency closure/independent packs, hash/bounds corruption, complete eviction, transient-only overflow, direct ROM, bounded caches and explicit unknowns. The local corpus run validates all scene sections and all 119 pack roundtrips. Toolchain probing completed; SH-2 GCC is absent from PATH, so no console build was attempted. Real-hardware/emulator runs, renderer timings, full gameplay and combined Mode 1 operation were **not run**.

Only code, documentation and derived factual metadata are committed. Original/extracted/converted binaries, art, text, audio, disassembly listings and local packs remain ignored. No remote push/publication is part of this phase. Phase 1 now targets cartridge boot with simultaneous 32X + Mega-CD Mode 1 diagnostics; full gameplay remains outside this phase.
