# Project goals

## Intended product

Create a native port of Little Big Adventure (1994), also known as Relentless: Twinsen's Adventure, for a real Sega Mega Drive + Mega-CD + 32X combination. The complete original game is the goal. The primary target is a 32X cartridge game with Mega-CD Mode 1 support: at most 4 MiB of cartridge ROM, at most 3,584 KiB used and at least 512 KiB reserved for future development. External cartridge RAM is optional after qualification and disabled by default. Pure CD boot is an optional secondary target. Phase 0/0B establishes feasibility evidence, analysis tools and a reproducible project skeleton; it does not implement the full engine.

| Requirement | Target / acceptance meaning |
|---|---|
| Execution | Native 68000/SH-2 programs; no emulated original CPU or whole-machine emulator |
| Boot and storage | Cartridge boot with simultaneous 32X and Mega-CD Mode 1 operation; prioritize shared resources in ROM and load independently bounded scene packs/audio from CD. Pure CD boot is optional |
| Hardware | Real PAL and NTSC combinations; emulator runs are preliminary evidence |
| Video | 320 × 224; original scene graphics, models and animations |
| Performance | Investigate sustained 20–25 FPS; publish measurements before accepting this target |
| Input data | European PlayStation data first; DOS data where justified by format and implementation costs |
| Language | English and German dialogue/text, with appropriate glyphs and language-specific resource selection |
| Sound | Original music, dialogue and effects through an explicitly converted hardware-suitable pipeline |
| Saves | Mega-CD internal backup RAM, with safe insufficient-space and corrupt-save handling |
| Distribution | Source and host tools without original proprietary assets or BIOS files |
| Reproduction | Pinned tools, input checksums, deterministic conversion and cartridge/disc image hashes |
| Planning caps | ROM 3,584 KiB; SH-2 SDRAM 192 KiB; Sub Program RAM 384 KiB; Word RAM 192 KiB; Main RAM 48 KiB used |
| Loading and lifetime | Explicit room/building/scene loading screens; complete old-scene resource eviction before the next bulk load; canonical state outside scene arenas |
| Streaming | Bounded foreground loads by default; background streaming only where gameplay fidelity requires it; investigate smaller independent subdivisions |
| CPU allocation | Compare A/B/C measured workloads; both SH-2s need not be exclusively renderers |

## Phase 0 deliverables and boundaries

Research the six requested upstream implementations/documentation sources, inspect locally supplied data without distributing its bytes, inspect the two local hardware-reference projects read-only, document hardware and memory tradeoffs, initialize directories and host tooling, run host-side checks, and commit the results. Every research claim must identify its source and distinguish verified observation, estimate, assumption and unresolved question.

CPU placement, renderer choice, source-base choice and audio scheduling remain hypotheses until the appropriate tests. An upstream engine that runs on a desktop or PlayStation is not evidence that it fits the 32X. A successful emulator boot is not evidence of physical hardware compatibility. Phase 1 begins with synthetic freely redistributable test data.

## Decision gates

* Boot and bounded cross-processor transfer on physical hardware must work before resource rendering is treated as a viable integration path.
* Representative resource working sets and executable maps must fit each physical store separately, with measured headroom.
* Before full gameplay implementation, the [mandatory feasibility gate](FEASIBILITY_GATE.md) must demonstrate the most demanding identifiable original scenes, complete dependency coverage and temporary loading/decompression peaks. Unresolved PS1 dependencies or unmeasured target costs mean an explicit not-passed result; prison-only or Jaguar/DOS results cannot establish PS1 fit.
* A static scene, animated character and script trace must match original behavior before broad scene coverage.
* Data conversion must preserve original game content and localization; any unavoidable quality/performance tradeoff must be measured and documented.
* A complete playthrough, save/reload testing and worst-case scene benchmarks are required before claiming a complete port.

See [the roadmap](IMPLEMENTATION_ROADMAP.md), [memory budget](MEMORY_BUDGET.md), [asset policy](LICENSE_AND_ASSET_POLICY.md) and [Phase 0B report](PHASE_0B_REPORT.md) for the current evidence and next decisions.
