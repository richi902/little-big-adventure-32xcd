# Development setup and reproducibility

Phase 0 host tools need Python 3.10+ standard library, Git and Make. No pip dependencies, BIOS, emulator or original data is needed for `make test`. From the repository root:

```sh
make test
make toolchain
make inventory
# Or specify a single CUE, quoted for spaces:
make inventory CUE='original/your disc.cue'
```

`make inventory` defaults to the `original/` directory and requires exactly one CUE. It writes ignored `build/original-inventory.json`; it never extracts assets or writes to the original input directory. The checked-in inventory is a factual snapshot for the supplied SLES-00698 image. Reports have sorted keys/paths, no host timestamps or absolute paths, and content hashes; the same bytes produce the same JSON. Current console source directories are placeholders. **There is no image builder, bootstrap or runnable port in Phase 0.** `build/` and `dist/` are local output directories, created as needed and ignored.

## Observed Apple Silicon host

Read-only PATH probes on 2026-12-10: Darwin arm64, Python 3.15.2, Apple clang 21.0.0, GNU Make 3.81, CMake 4.4.4, Ninja 1.13.2, Git 2.54.0, m68k-elf GCC 16.2.0 and mkisofs 3.02a09. No sh-elf-gcc, z80asm, vasmm68k_mot or xorriso was found by the recorded probe. These version strings describe this machine, not a reproducible console toolchain. Other installed executables outside PATH were not exhaustively audited. Rerun `make toolchain` for current state.

## Candidate console tools

[andwn/marsdev](https://github.com/andwn/marsdev/tree/3318d3f39823154b24ce48bfa5d8fe6e3f6cde3f) is the preferred toolchain experiment: cross-platform 68000 and SH-2 GCC/binutils with macOS instructions. The inspected root Makefile defaults to GCC 15.2.0 and requires `makeinfo` plus `wget`; native Xcode command-line tools and suitable build prerequisites are also needed. Its immutable source and compiler-builder submodule pins are recorded in [toolchain-candidates.json](../tools/toolchain-candidates.json). Use explicit `m68k-toolchain` and `sh-toolchain` targets; default `all` builds SGDK and is not the minimal path. This task did not install or compile a compiler.

Use freestanding 68000 objects (`-m68000`) for both 68ks and SH-2 objects (`-m2 -mb`) as initial compiler settings to verify. Keep one ABI per CPU family, explicit integer sizes, separate link scripts/startup/stacks and inspected runtime helpers. GNU assembler reduces dependencies; vasm may be evaluated only if selected startup code needs its dialect. SGDK can inform MD VDP work but does not supply a proven combined CD/32X bootstrap. CMake/Ninja are available but not necessary for the current tiny host workflow. Z80 tools are optional until a real Z80 service is selected; a defined reset/bus state is sufficient for the first diagnostics.

mkisofs is available for evaluation, but ISO generation alone does not make a bootable 32X-CD image or produce the required audio-track layout. Phase 1 must implement or select a provenance-audited region-aware bootstrap and deterministic image writer. Avoid proprietary SDK/BIOS material. Original target data and boot-header provenance are separate concerns.

## Reproducible console build gate

A revision pin is not a complete reproducible compiler supply chain. Before Phase 1 acceptance, record compiler/binutils source archive hashes, configure flags, patch hashes, transitive versions, host/container architecture and all linked libraries/runtime helpers. A Linux container can pin tools but does not prove a native Apple Silicon macOS build; test the chosen path explicitly. Do not depend on floating Homebrew versions or `latest` container tags for release images.

The eventual builder must normalize `SOURCE_DATE_EPOCH`, filesystem order, timestamps, volume identifiers, audio pregaps/track order, padding and build paths; run offline once prerequisites are cached. Its manifest must include compiler identity, code/pack schema, original input hashes and output image hashes. Build twice from clean separate output directories and require byte equality. Preserve per-CPU maps and size reports, disassemble boot/DMA/interrupt code, and enforce physical memory ASSERTs. All these are Phase 1 gates; Phase 0 only demonstrates deterministic host metadata output.
