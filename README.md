# Little Big Adventure 32X-CD

Research, host tooling and synthetic hardware diagnostics for a native Little Big Adventure (1994) port to Sega Mega Drive + Mega-CD + 32X. The primary target boots from a **32X cartridge of at most 4 MiB with Mega-CD Mode 1 support**; external cartridge RAM is optional after qualification and disabled by default. Cartridge use is capped at **3,584 KiB**, leaving at least 512 KiB for development. User-provided originals supply the resources. Targets also include the complete game, PAL/NTSC, 320 × 224, English/German and internal backup-RAM saves. Pure CD boot is an optional secondary target. 20–25 FPS is a benchmark goal, not an achieved result.

**Status: Phase 1 synthetic diagnostic cartridge and BIN/CUE builder, with emulator validation. Physical hardware validation is pending.** The supplied European PS1 disc has been inventoried; Phase 0B recovers 119 scene records and their resource boundaries. Retail semantic compatibility, native memory fit and hardware performance remain unproven.

Loading screens at room, building and scene boundaries are explicitly accepted. Default to complete scene-resource eviction and bounded foreground loading, with gameplay state stored independently. Full gameplay implementation must wait for the [mandatory feasibility gate](docs/FEASIBILITY_GATE.md): demanding original scenes and temporary load/decompression peaks must fit, and the SH-2 CPU split must follow measured A/B/C workloads. **The gate has not passed.** See the [Phase 0B findings](docs/PHASE_0B_REPORT.md) for recovered resources, measured coverage and remaining unknowns.

Recommended primary donor: selectively adapted ScummVM TwinE LBA1 semantics/parsers, subject to GPL-3.0-or-later integration review and measured code size. The complete desktop framework is outside the proposed memory budget. No upstream engine code or proprietary assets are included.

## Host workflow

Requires Python 3.10+ standard library, Git and Make. Phase 1 resource tests also use Clang with address/undefined-behavior sanitizers:

```sh
make test        # Synthetic fixtures; no originals required
make toolchain   # Read-only tool availability report
make inventory   # Read original/*.cue + sibling BINs; write ignored build/ metadata
make phase0b     # Recover retail scenes; compare nine ROM layouts and three memory models
```

Place your own originals under `original/`. The inspector supports exactly one separate-file CUE in that directory, or `make inventory CUE='path/to/disc.cue'`. See [development setup](docs/DEVELOPMENT_SETUP.md) for limitations, toolchain candidates and future deterministic image-building gates. No game/BIOS downloads are performed.

## Research

Start with [the Phase 0B report](docs/PHASE_0B_REPORT.md), [hybrid architecture](docs/HYBRID_ARCHITECTURE.md), [goals](docs/PROJECT_GOALS.md) and [implementation roadmap](docs/IMPLEMENTATION_ROADMAP.md). The [Phase 0 report](docs/PHASE_0_REPORT.md) preserves the earlier research baseline.

| Area | Document |
|---|---|
| Phase 1 diagnostic implementation and limits | [Phase 1 report](docs/PHASE_1_REPORT.md) |
| Hardware procedures | [Hardware guide](docs/PHASE_1_HARDWARE_TEST_GUIDE.md) |
| Optional expansion profiles | [External RAM interface](docs/EXTERNAL_RAM_INTERFACE.md) |
| Transfer paths and timing limits | [Transfer benchmarks](docs/TRANSFER_BENCHMARKS.md) |
| Phase 0B measured findings and reproduction | [Phase 0B report](docs/PHASE_0B_REPORT.md) |
| Primary deployment and budgets | [Hybrid architecture](docs/HYBRID_ARCHITECTURE.md) |
| 2/3/4 MiB cartridge comparison | [ROM resource budget](docs/ROM_RESOURCE_BUDGET.md) |
| Regional lifetimes and cache scenarios | [Scene memory analysis](docs/SCENE_MEMORY_ANALYSIS.md) |
| Ranked scene demands and remaining unknowns | [Worst-case memory analysis](docs/WORST_CASE_MEMORY_ANALYSIS.md) |
| Compared sources, licenses and selection | [Upstream analysis](docs/UPSTREAM_ANALYSIS.md) |
| Jaguar status, cartridge layout and transferable techniques | [Jaguar reference investigation](docs/JAGUAR_REFERENCE.md) |
| Required all-scene/load-peak proof before gameplay | [Mandatory feasibility gate](docs/FEASIBILITY_GATE.md) |
| Local disc identity, formats, compression and localization | [PS1 resource analysis](docs/PS1_RESOURCE_ANALYSIS.md) |
| Native engine boundaries and offline conversion | [Engine architecture](docs/ENGINE_ARCHITECTURE.md) |
| CPU/device roles and local hardware references | [Hardware architecture](docs/HARDWARE_ARCHITECTURE.md) |
| Physical memory regions and provisional allocations | [Memory budget](docs/MEMORY_BUDGET.md) |
| Backgrounds, polygons, occlusion and alternatives | [Rendering strategy](docs/RENDERING_STRATEGY.md) |
| Ownership, FIFO/DMA and loading | [CD streaming strategy](docs/CD_STREAMING_STRATEGY.md) |
| PCM, CDDA, speech and load concurrency | [Audio strategy](docs/AUDIO_STRATEGY.md) |
| Source provenance and proprietary data handling | [License and asset policy](docs/LICENSE_AND_ASSET_POLICY.md) |

[Full resource metadata](docs/research/original-inventory.json), [flat inventory](docs/research/resource-inventory.csv) and [all disc hashes](docs/research/disc-sha256.txt) contain factual metadata only. Findings distinguish observed bytes/source/manual facts, arithmetic, proposed designs and unresolved questions. No Phase 0 result establishes real-hardware compatibility.

## Repository layout

```text
src/main68k/   Main 68000 platform code placeholder
src/sub68k/    Mega-CD Sub 68000 placeholder
src/sh2/       Master/slave SH-2 placeholder
src/z80/       Optional Z80 service placeholder
src/common/   Bounded resource interface and ownership-aware windows
src/diagnostic/ Four-CPU synthetic cartridge / Mode 1 diagnostics
tools/        Read-only host inspection and tool probes
tests/        Synthetic host format fixtures
docs/         Research, budgets, evidence and acceptance gates
original/     Ignored user-supplied media; no assets in Git
third_party/  Research source pins; no vendored engine code
build/        Ignored intermediate reports/extractions (created locally)
dist/         Ignored distribution staging (created locally)
```

Build and test the synthetic diagnostic using the [Phase 1 report](docs/PHASE_1_REPORT.md) and [hardware guide](docs/PHASE_1_HARDWARE_TEST_GUIDE.md). Physical PAL/NTSC timing, broader transfer matrices and long-run qualification remain open; the feasibility gate still blocks integrated gameplay.
