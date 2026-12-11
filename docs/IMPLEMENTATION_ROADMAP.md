# Implementation roadmap

Status: Phase 0B host analysis complete; Phase 1 diagnostic implementation delivered with emulator evidence, physical acceptance still open. Later phases remain gated. Every phase is independently testable. Synthetic fixtures should precede original-data integration. **Phase 3F is a mandatory stop before Phase 4 gameplay integration:** demonstrate demanding original-scene fit, including temporary load/decompression peaks, before implementing the full gameplay architecture. Current PS1 coverage and hardware measurement status are recorded in [the Phase 0B report](PHASE_0B_REPORT.md); unresolved dependencies or target costs prevent that pass. Earlier phases may perform isolated diagnostics, extraction/conversion and renderer/animation spikes. Hardware evidence must record image SHA-256, Git revision, toolchain versions, console/add-on models and revisions, region/BIOS, video mode, media/drive or optical-drive emulator, and exact procedure. Keep raw counters/logs and failure cases. An ODE result is separate from an optical-drive result.

## Phase 1 — Cartridge boot, 32X + Mega-CD Mode 1 diagnostics

Scope: minimal 32X cartridge bootstrap with simultaneous Mega-CD Mode 1 operation, Main/Sub 68000 and both SH-2 heartbeats, region detection, 320 × 224 indexed test frame, timer calibration, memory guards, direct-ROM access, transfer diagnostics and exception reporting. The cartridge is at most 4 MiB, with 3,584 KiB used maximum and at least 512 KiB reserved. Pure CD boot is a separate optional experiment. Do not port gameplay yet. Establish a single-SH-2 baseline before adding dual-SH-2 work.

Implemented diagnostics, output paths and remaining limits are in [Phase 1](PHASE_1_REPORT.md), [hardware guide](PHASE_1_HARDWARE_TEST_GUIDE.md) and [benchmarks](TRANSFER_BENCHMARKS.md). Optional external RAM stays disabled pending separate qualification. The six simulated profiles do not establish hardware access.

Reproducible procedure:

1. Build synthetic cartridge and diagnostic data disc twice from a clean checkout with pinned tools; compare cartridge/disc and component hashes. Inspect maps for physical-region overflow, bootstrap reserved areas and the 3,584 KiB ROM-use cap. Enforce used-memory targets of 192 KiB SH-2 SDRAM, 384 KiB Sub Program RAM, 192 KiB Word RAM and 48 KiB Main RAM; guard the remaining physical capacity.
2. Cold boot the cartridge on documented PAL and NTSC Mega Drive + 32X + Mega-CD combinations. Initialize Mega-CD Mode 1 with an explicitly documented startup order; verify Sub startup, drive/CDC, Word RAM ownership, PCM and BRAM service availability, then both SH-2s remaining live during all concurrent service tests. Repeat 20 cold boots and 20 reset boots per combination, including absent/invalid media with a resident retry screen. Display build ID, detected video rate, all CPU heartbeats and bounded test status. Record cartridge decode/mapping and BIOS entry assumptions; do not treat a standalone Mega-CD or 32X boot as combined-system proof.
3. Run address/data patterns in all safely usable RAM, excluding executing code, BIOS state, live display and save memory. Check guards and restore video. Exercise both framebuffer banks and line tables.
4. Transfer a seeded byte sequence CD → Sub RAM → Word RAM → Main relay → SH-2 destination, or a separately documented verified route. Test zero/rejected sizes, 1, 2, 15, 16, 511, 512, 2,048 and multi-sector payloads, unaligned requests rejected or handled explicitly, bank-edge and destination-edge cases. Compare end-to-end CRCs for 10,000 bank exchanges and at least 64 MiB total payload, with both SH-2s active and with rendering on/off.
5. Compare polling/FIFO/DMA variants separately. For SH-2 DMA record SAR, DAR, TCR, CHCR, DMAOR and completion/error status; enable only after alignment, request source and channel configuration are initialized. Test cache-through/coherency policy rather than relying on emulator defaults.
6. Inject missing acknowledgement, delayed completion, invalid length, duplicate/stale sequence and a cancelled read in the diagnostic harness. A timeout must identify stage, owner, sequence, registers and recovery state within a configured ≤2 s software deadline. Physical drive-error timing may use a documented longer bound; no unbounded spin is acceptable.
7. Measure direct ROM reads/execution versus copied hot code, concurrent Main/SH-2 ROM accesses, bytes/s, transfer latency and frame time with one/both SH-2s, SDRAM/framebuffer contention, CPU copy/DMA, 1M/2M Word RAM modes, and PCM enabled/disabled. Verify that every Mode 1 transfer leaves the cartridge and 32X mappings usable. Report medians and worst observed times. Run a 30-minute soak per hardware combination.

Acceptance: cartridge boot and simultaneous 32X + Mega-CD Mode 1 operation succeed for every specified boot; zero CRC errors, guard corruption, ownership violations or unexplained stalls; injected faults reach a visible bounded error/recovery path; both regions preserve timer-based game-time units; raw benchmark results and exact reproduction instructions are retained. Results validate the tested combinations only. If one mode fails, keep the known-good route and log the failure; do not hide it by accepting emulator-only success.

## Phase 2 — Resource extraction and original static isometric scene

Scope: deterministic data inspection/conversion, scene dependency pack, palette and static scene display. Recover and inventory the complete supported scene corpus and transitive dependencies for Phase 3F; a representative scene display is only an intermediate result. Investigate independently loadable subdivisions if a scene's closure exceeds a regional cap, preserving offscreen gameplay dependencies. Keep source originals and generated resources ignored.

Procedure: hash the supported input disc, run the host inspector/converter twice, compare manifests and pack hashes, validate archive/entry bounds and decoded sizes, and compare the selected prison-scene background against a captured original reference. Render the same pack on both physical regions for 30 minutes while forcing repeated unload/reload and nearby-scene reads.

Acceptance: serial/revision support is explicit; identical inputs produce identical outputs; malformed lengths and missing resources fail without output overruns; the scene has correct projection, palette, bricks and foreground occlusion; measured steady/transition memory fits regional caps; 1,000 scene reloads have no CRC or ownership failures. Any format category not yet decoded stays labeled unsupported.

## Phase 3 — Character polygon rendering and animation

Scope: model conversion, integer transforms, polygon sorting/fill, animation interpolation and static-background restoration. Compare renderer options using the same model/pose corpus.

Procedure: emit deterministic original-engine reference poses and rotations, compare projected landmarks and animation event order on the host, then run idle/walk/run/turn and overlapping actors on hardware. Include maximum observed polygon/vertex counts, palette changes and screen-edge clipping. Restore clean backgrounds under repeated actor movement.

Acceptance: no cracks, incorrect clipping, persistent trails or foreground-depth errors in the declared corpus; reference pose/event checks pass; guards remain intact; publish frame times and memory high-water marks for PAL and NTSC. The 20–25 FPS target is evaluated against measured scene complexity, not a single idle model.

## Phase 3F — Mandatory full-game architecture feasibility gate

Scope: complete the [feasibility gate](FEASIBILITY_GATE.md) before integrated gameplay work. Demonstrate the most demanding identifiable original scenes through bounded resource/renderer/workload harnesses, including scripts/collision workload probes needed to cost the proposed gameplay owner. This is a feasibility spike, not the beginning of full gameplay implementation.

Procedure: emit all-scene/subdivision dependency and workload manifests; rank residency, load/decode peaks, actor/animation populations, original model complexity, foreground overlap, camera changes and script/collision bursts. Name the worst scene IDs and replay states. Compare A/B/C CPU configurations using the same correct-content workload, static-cache/dirty/offline-metadata alternatives and optional ASIC preparation. Produce linked code maps and a stage-by-stage live-allocation proof per physical store. On PAL/NTSC hardware exercise the demanding scenes, complete old-scene eviction, bounded decompression and next-scene admission with active audio, injected failures and preserved canonical state.

Optional external RAM can enter the proof only through its subsequently qualified profile and measured transfer costs; it does not waive semantic, lifetime, fidelity or hardware requirements.

Acceptance: every row of the gate's pass record has linked measured evidence, defined reserve and complete supported-input coverage. No two complete scene resource sets coexist; no temporary input/output/history buffer or code/stack allocation escapes the caps. Chosen CPU placement meets documented timing/fidelity requirements on the demanding corpus, or a revised requirement has explicit user acceptance. Subdivision preserves required offscreen behavior. If PS1 formats prevent identification or sizing, record **not passed** and continue only format/diagnostic/conversion research; do not infer feasibility from DOS/Jaguar or prison-only success.

## Phase 4 — Playable initial prison scene

Prerequisite: Phase 3F has passed. Scope: fixed simulation timing, input, collision, actor state, movement/life-script subset, dialogue and interactions required for the initial scene.

Procedure: replay a fixed input/event script from a known initial state on the behavioral reference and the port, logging actor positions, flags, script PCs and scene events. Repeat at PAL and NTSC video rates, with deliberately delayed frames and resource responses. Test all reachable initial-scene interactions and collision boundaries.

Acceptance: event ordering and relevant state match the reference within explicitly chosen numeric tolerances; delayed rendering does not accelerate or halt game time; no required interaction deadlocks; all scene resources stay within the measured caps on real hardware. Unsupported script operations produce a diagnostic rather than silently continuing.

## Phase 5 — Prison escape and first exterior scene

Scope: full initial escape sequence, scene transitions, resource replacement and persistent quest/player state.

Procedure: replay a documented escape route from cold boot through the first exterior scene; cross the scene boundary 100 times with controlled states; repeat during speech/effects playback and at low spare-memory conditions. Compare state/event traces to the reference.

Acceptance: the route completes on both physical regions; correct inventory, flags, spawn and camera state survive transitions; no old-scene pointers, leaked arena space or audio-buffer starvation; transition time distribution and peak memory are recorded. Loading screens are explicitly accepted at room/building/scene transitions and old-scene eviction precedes new-scene bulk loading by default. Retry after failed loading preserves canonical state and needs no old resource arena. No background streaming is required unless gameplay fidelity demands it.

## Phase 6 — Complete scene and gameplay systems

Scope: remaining movement/life opcodes, collision modes, AI behaviors, inventory, objects, combat, camera, environment effects and all scene transitions.

Procedure: retain and extend the complete scene/dependency inventory established by Phase 3F, revalidating its budgets whenever code, packs or resource lifetimes change. Convert every resource category, validate every scene pack, and replay targeted tests for each opcode/AI/collision behavior. Maintain a transition and quest-coverage matrix; exercise worst-case actor/model/brick scenes on hardware.

Acceptance: no unhandled reachable opcode or unresolved scene dependency; pack sizes fit their declared stores; documented gameplay regression suite passes; representative worst cases have measured timing and margin. A map that merely loads is not counted as completed gameplay coverage.

## Phase 7 — Audio, localization and save games

Scope: original music/effects/voices, English/German text and voice selection, fonts and safe internal-BRAM saves.

Procedure: compare a documented cue/dialogue corpus against original playback; test speech while repeatedly loading resources, music transitions, mute/stop/resume and end-of-stream markers. Exercise German glyphs, long lines and every text-bank selection. Query BRAM free blocks; write a versioned checksum-protected save; cold power-cycle and reload; compare canonical state. Test full BRAM, a truncated/corrupt save, an unknown version and interruption during save, preserving unrelated files.

Acceptance: required cues and languages are present and correctly selected; no audible underruns in the declared simultaneous-load stress test; 100 save/power-cycle/reload checks restore expected state; invalid/full saves fail visibly without autoformatting or corrupting other files. If two-copy journaling cannot fit, use and document a tested alternative and its interruption limits. Save storage must remain internal BRAM; any resource expansion must use the explicitly qualified architecture profile.

## Phase 8 — Complete game integration and optimization

Scope: complete game, release builder, regression stabilization and measured optimization.

Procedure: perform complete English and German playthroughs from new game through ending on real hardware, using save/reload at chapter/quest checkpoints. Test all supported disc revisions/regions separately. Rebuild release images twice in the pinned environment; compare hashes. Run a fixed worst-case benchmark suite and publish frame-time percentiles, missed deadlines, CD wait times and memory maxima.

Acceptance: complete-game coverage and known issues are explicit; no blocker in either required language; deterministic images from the same authorized inputs; no original assets/BIOS in tracked files; tested configurations identify either the no-expansion baseline or a subsequently qualified external RAM profile, with separately conserved boot/code storage. The performance goal is 20–25 FPS where benchmarks support it; failures require a documented scope/quality decision, not an unsupported compatibility claim. Retain the single-CPU baseline when evaluating parallel optimization.

## Gates that remain open after Phase 0

No timeline is claimed before Phase 1 bandwidth and Phase 2/3 working-set measurements. The recommended primary source is a selective adaptation of ScummVM TwinE semantics and endian-safe parsers, subject to a GPL-3.0-or-later file audit and a bounded extraction spike; the complete ScummVM runtime is not budgeted. Renderer and CPU placement decisions follow A/B/C comparative measurements. Phase 3F closes full-game regional memory/load peaks and demanding-scene architecture fit before gameplay integration. Any remaining PS1 coverage or hardware uncertainty keeps it open; see the [Phase 0B report](PHASE_0B_REPORT.md). Later phases must preserve and rerun that evidence as implementation grows, including audio/load scheduling and canonical/save-state sizing.
