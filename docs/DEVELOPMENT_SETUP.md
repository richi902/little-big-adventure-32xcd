# Development setup and reproducibility

Phase 0 host tools need Python 3.10+ standard library, Git and Make. No pip dependencies, BIOS, emulator or original data is needed for `make test`. From the repository root:

```sh
make test
make toolchain
make inventory
# Or specify a single CUE, quoted for spaces:
make inventory CUE='original/your disc.cue'
```

`make inventory` defaults to the `original/` directory and requires exactly one CUE. It writes ignored `build/original-inventory.json`; it never extracts assets or writes to the original input directory. The checked-in inventory is a factual snapshot for the supplied SLES-00698 image. Reports have sorted keys/paths, no host timestamps or absolute paths, and content hashes; the same bytes produce the same JSON. Phase 0 had only source placeholders. Phase 1 adds `src/diagnostic` and `tools/phase1`; see the Phase 1 report for current builder, native source toolchain and emulator procedures. There is no game engine. `build/` and `dist/` are local output directories, created as needed and ignored.

## Observed Apple Silicon host

Read-only PATH probes on 2026-12-10: Darwin arm64, Python 3.15.2, Apple clang 21.0.0, GNU Make 3.81, CMake 4.4.4, Ninja 1.13.2, Git 2.54.0, m68k-elf GCC 16.2.0 and mkisofs 3.02a09. No sh-elf-gcc, z80asm, vasmm68k_mot or xorriso was found by the recorded probe. These version strings describe this machine, not a reproducible console toolchain. Other installed executables outside PATH were not exhaustively audited. Rerun `make toolchain` for current state.

## Candidate console tools

[andwn/marsdev](https://github.com/andwn/marsdev/tree/3318d3f39823154b24ce48bfa5d8fe6e3f6cde3f) is the preferred toolchain experiment: cross-platform 68000 and SH-2 GCC/binutils with macOS instructions. The inspected root Makefile defaults to GCC 15.2.0 and requires `makeinfo` plus `wget`; native Xcode command-line tools and suitable build prerequisites are also needed. Its immutable source and compiler-builder submodule pins are recorded in [toolchain-candidates.json](../tools/toolchain-candidates.json). Use explicit `m68k-toolchain` and `sh-toolchain` targets; default `all` builds SGDK and is not the minimal path. This task did not install or compile a compiler.

Use freestanding 68000 objects (`-m68000`) for both 68ks and SH-2 objects (`-m2 -mb`) as initial compiler settings to verify. Keep one ABI per CPU family, explicit integer sizes, separate link scripts/startup/stacks and inspected runtime helpers. GNU assembler reduces dependencies; vasm may be evaluated only if selected startup code needs its dialect. SGDK can inform MD VDP work but does not supply a proven combined CD/32X bootstrap. CMake/Ninja are available but not necessary for the current tiny host workflow. Z80 tools are optional until a real Z80 service is selected; a defined reset/bus state is sufficient for the first diagnostics.

mkisofs is available for evaluation, but ISO generation alone does not provide cartridge boot, simultaneous 32X/Mega-CD Mode 1 initialization or the required audio-track layout. Phase 1 must implement or select a provenance-audited 32X cartridge bootstrap, Mode 1 initialization and deterministic cartridge/disc writer. Pure CD boot is an optional secondary path. Avoid proprietary SDK/BIOS material. Original target data and boot-header provenance are separate concerns.

## Reproducible console build gate

A revision pin is not a complete reproducible compiler supply chain. Before Phase 1 acceptance, record compiler/binutils source archive hashes, configure flags, patch hashes, transitive versions, host/container architecture and all linked libraries/runtime helpers. A Linux container can pin tools but does not prove a native Apple Silicon macOS build; test the chosen path explicitly. Do not depend on floating Homebrew versions or `latest` container tags for release images.

The primary build must cap cartridge ROM at 4 MiB and used ROM at 3,584 KiB, reserve at least 512 KiB, and enforce 192/384/192/48 KiB used-memory caps for SH-2/Sub/Word/Main RAM respectively. No external RAM is assumed by default; subsequently qualified external profiles are optional and require their own cartridge boot/data partition proof. The eventual builder must normalize `SOURCE_DATE_EPOCH`, filesystem order, timestamps, volume identifiers, audio pregaps/track order, padding and build paths; run offline once prerequisites are cached. Its manifest must include compiler identity, code/pack schema, original input hashes and output cartridge/disc hashes. Build twice from clean separate output directories and require byte equality. Preserve per-CPU maps and size reports, disassemble boot/DMA/interrupt code, and enforce physical memory ASSERTs. All these are Phase 1 gates; Phase 0 only demonstrates deterministic host metadata output.

## Phase 0B host analysis

`make phase0b` uses the user-supplied single retail Track 01 BIN under `original/`, validates ISO/HQR and the SLES-00698 loader signature, recovers all 119 scene rows and writes metadata, nine ROM comparisons, three regional memory models, allocation traces and independent scene packs under ignored `build/phase0b/`. Originals are read only. `make packing` and `make memory` repeat the standalone simulators after this inventory exists. `make memory` emits the full raw-residency trace/result; `configs/scene_memory_bounded.json` selects the documented alternative.

Every shipped tool uses Python's standard library. The one-time investigation used local Capstone to inspect MIPS loader instructions after REA rejected PS-X EXE; Capstone is not a runtime dependency. Other disc revisions are not guessed. See [Phase 0B](PHASE_0B_REPORT.md) for reproduction, provenance and unknown semantic/target measurements. Only the metadata snapshots in `docs/research/phase0b-*` belong in Git; derived asset packs and disassembly stay ignored.

## Phase 1 native environment

`make phase1-toolchain` builds GNU binutils 2.42 and freestanding GCC 14.2.0 for m68k-elf and sh-elf entirely under ignored `build/phase1-toolchain`. Both GNU tarballs have SHA-256 pins in the script. `SOURCE_CACHE=/path/to/cache` uses existing archives read-only, with copied archives verified before extraction. `TARGETS=m68k-elf` or `TARGETS=sh-elf` builds one family. Main/Sub use `-m68000`; both SH-2s use `-m2 -mb`. The libgcc build uses `-m68000 -msoft-float` for 68000 and `-m2 -mb` for SH-2; application flags alone do not constrain prebuilt runtime helpers. Only libgcc runtime helpers are linked; no hosted libc or SGDK.

The observed native host prerequisites are Apple clang 21 / Darwin arm64, GNU Make 3.81, gmp 6.3.0, mpfr 4.2.2 and libmpc 1.4.1. The script checks the math-library versions and uses system zlib to avoid bundled zlib incompatibility with the current Apple SDK. It never installs Homebrew packages or changes neighboring projects. Compiler supply-chain reproduction still depends on the recorded Apple SDK/host libraries; a hermetic host bootstrap is not claimed. Source rebuild logs stay in the per-family build directories.

The pinned Marsdev revision and builder submodule pins in `tools/toolchain-candidates.json` remain recorded. Its default is GCC 15.2.0 and its minimal targets are m68k-toolchain/sh-toolchain, not SGDK. It is not the toolchain used for these diagnostics. A direct, hashed GNU 14.2.0 build reuses the already functioning local SH-2 infrastructure and avoids floating toolchain-builder downloads.

`make phase1 BOOT_BLOCK=/private/input` prefers these project-local tools, then an explicitly supplied `M68K_PREFIX`/`SH_PREFIX` or the previously installed tools. `build.json` records actual compiler/binutils hashes/configure flags, source digests, executable sizes and image hashes. Per-family maps, size reports and disassemblies are emitted alongside the images. Two clean output directories must produce byte-identical cartridge/BIN/CUE artifacts; see the report for the observed result.

`make phase1-emulator PICODRIVE=/path/to/pinned/checkout` uses an external native PicoDrive libretro core. The harness compiles only a read-only observation helper in this repository's ignored output directory; it never rebuilds or edits that checkout. A private BIOS argument enables the combined fixture. All frontend controller inputs exercise the actual ROM; CPU state is never patched. Optical/ODE and PAL/NTSC physical runs remain separate acceptance work.
