# License and asset policy

Status: repository handling policy and unresolved integration decisions, 2026-12-10. It does not grant rights to the game, its trademarks, source code, SDKs or BIOS images. Phase 0 imports no upstream engine code or proprietary assets. No project-wide software license is selected in this phase; a maintainer decision and file-level provenance audit must precede code integration and distribution.

## Source provenance

The inspected official and community repositories carry GPL version 2 text; the Twin-e README explicitly permits GPL-2.0-or-later. Current ScummVM TwinE files carry GPL-3.0-or-later headers. Do not infer an `-or-later` grant from the generic appendix of a COPYING file. The PlayStation reverse-engineering repository also requires a per-file audit of translated/inherited material. See [the pinned upstream analysis](UPSTREAM_ANALYSIS.md) for exact revisions and links.

The additional [Jaguar reference](JAGUAR_REFERENCE.md) has GPL version 2 text and an explicit v2.0 README, with inherited community/PSX/DS/HS engine provenance. It is a research reference, not an imported donor. Resolve exact file/dependency permissions before combining any of it with the proposed TwinE code; the build's Atari SDK-header dependency is not automatically licensed by its root GPL notice. Its DOS/GOG game data and generated cartridge resources remain proprietary derivatives.

Using GPL-2.0-or-later material in a GPLv3-compatible combined program is a different decision from importing material limited to GPLv2. Do not combine GPLv2-only code with GPLv3-only requirements under a generic “GPL” label. Establish the permission of each file, dependency and generated component before copying. The availability of official source does not establish a license for its game assets or original platform libraries.

References: [Twin-e repository and license notices](https://github.com/LBALab/twin-e), [official source repository](https://github.com/2point21/lba1-classic), [community source](https://github.com/LBALab/lba1-classic-community), [ScummVM TwinE sources](https://github.com/scummvm/scummvm/tree/master/engines/twine), [PS1 reconstruction](https://github.com/vs-sr-dev/psx-lba). The licensing comparison is technical integration guidance; unresolved notices remain a release gate.

Local hardware-reference projects are read-only research inputs. Reuse designs and measured lessons with attribution; copying startup assembly, BIOS-call wrappers, diagnostics or build scripts requires checking the exact file's license. A missing license is not an implicit reuse grant. Do not copy proprietary Sega/Sony SDK code, boot ROMs or BIOS bytes into the repository or builder. Bootstrap/header material must have documented redistributable provenance before a release image is generated.

## Original and generated data

* Users supply their own lawfully obtained originals under `original/`. Do not fetch replacement images or original resources from unauthorized sources.
* Original disc tracks, filesystem extractions, resource archives, dialogue, models, audio, video, BIOS files and converted derivatives stay ignored. This includes tiny samples or screenshots containing game artwork unless separately authorized for distribution.
* Commit host tools, format descriptions, sizes, checksums and other factual inventory metadata. Do not embed proprietary byte dumps in tests, documentation, generated C arrays or test fixtures.
* Host tests use synthetic, newly authored fixtures. Generated game packs, images and temporary extraction outputs belong under ignored `build/` or `dist/` paths.
* The final cartridge/disc image builder must validate a declared supported input and produce the images locally. The primary architecture uses at most 4 MiB cartridge ROM plus Mega-CD Mode 1; cartridge-resident converted resources have the same proprietary-data restrictions as CD packs. A downloadable prebuilt game image containing original assets is outside this repository's distribution scope.

## Required checks before integration or release

1. Record each imported source's URL, immutable revision, file list, SPDX interpretation and modification notes under `third_party/`; preserve notices and required source/build material.
2. Pin toolchains and libraries, preserve their notices and distinguish host tools from linked runtime code. Audit compression/audio libraries and startup code as well as gameplay code.
3. Inspect the complete staged diff and tracked-file list before committing. Exclusions are a guard, not a proof: assets can be renamed, and generated text can contain proprietary content. Inspect generated reports for embedded bytes.
4. Verify original-data, BIOS, disc-image and generated-resource paths are ignored; keep research clones out of tracked content. Never force-add assets.
5. For a distributable build, resolve source-license compatibility and boot-material provenance first; supply required corresponding source and reproducible build instructions.

No unsupported statement of asset redistribution permission is made. Questions about commercial release, public binary distribution or specific rights-holder grants must be resolved from actual permissions before release work proceeds.

## Phase 1 local diagnostic exception and provenance

Phase 1 introduces synthetic diagnostics and the ISC-licensed Mode 1 adaptation documented in [platform provenance](../third_party/PHASE_1_PROVENANCE.md). The mandatory 32X security block is an explicit hash-checked external build input. No bytes from it, or from any BIOS, are vendored in tracked source. Local ignored hardware-test images contain that external block; this does not establish a redistribution grant or a redistributable release. Runtime BIOS expansion reads the user's attached Mega-CD BIOS into its Program RAM. The prior prohibition on copying platform material into tracked source/build scripts remains; the private input/output boundary is explicit.
