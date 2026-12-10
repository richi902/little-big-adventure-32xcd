# Original disc and resource analysis

Research date: 2026-12-10. **Observed** means local bytes parsed read-only. **Derived** means arithmetic or a validated structural interpretation. **Hypothesis** and **unresolved** are not compatibility claims. No extracted game payload is committed.

## Disc identity and search boundary

Observed input: one CUE and 27 BIN files immediately under `original/`, plus host `.DS_Store`; no separate DOS installation or second disc image was present. `SYSTEM.CNF` boots `cdrom:\SLES_006.98;1`; the target has a PS-X EXE header. This identifies **SLES-00698**, European retail PlayStation data. The [PSX Data Center entry](https://psxdatacenter.com/games/SLES-00698.html) independently lists PAL, five text languages and 27 tracks. The serial and filename do not authenticate a particular pressing.

**Revision unresolved:** there is no verified revision/dump-database match. The PVD creation field contains a 1997-02-22 timestamp, which is not a revision identifier. SHA-256 identifies the exact local bytes for later comparison, not authenticity. Subchannel/EDC/ECC and physical disc identifiers were not validated.

| Item | Observed value |
|---|---|
| CUE SHA-256 | `3eb8a4b1d6ac50cb5ba1f578d0e5a3b3604723ed348d5e719e6c4113c6b1a46a` |
| Data BIN SHA-256 | `493beca7b6a36ff5206d81aa454771fe30f84ce2d8e11ff874a6d122384f0c16` |
| Track 01 | MODE2/2352; 284,112,192 bytes; 120,796 raw sectors; INDEX 01 at file sector 0 |
| Tracks 02–27 | AUDIO; separate files; each has INDEX 00 at 0 and INDEX 01 at 150 sectors |
| Total physical BIN bytes | 642,326,496, including stored audio pregaps |
| Filesystem | ISO9660; system ID PLAYSTATION; blank volume ID; declared volume space 273,098 sectors |
| File records | 98, excluding directories and dot entries |

All 28 file hashes, track byte/sector counts and CUE indexes are in [disc-sha256.txt](research/disc-sha256.txt) and [the full metadata inventory](research/original-inventory.json). The latter includes file LBAs, logical sizes, readable-file hashes and per-HQR-entry sizes/decoded hashes. [resource-inventory.csv](research/resource-inventory.csv) is the flat file inventory.

## Raw sectors and virtual audio files

Resource sectors read successfully as Mode 2 Form 1: the reader verifies sync and duplicate XA subheaders, then reads 2,048 user bytes at offset 24. It explicitly refuses Form 2 through this path. STR sectors sampled separately contain the standard STR video-sector signature and use XA Form 2; no movie was decoded. The distinction follows [PSX-SPX sector/ISO documentation](https://psx-spx.consoledev.net/cdromformat/) and [media format documentation](https://psx-spx.consoledev.net/cdromfileformats/).

The nine root `TRACK*.WAV` and seventeen `JINGLES/*.WAV` records point beyond the data BIN. **Derived and checked for all 26:** their LBA equals a CUE audio track's global INDEX 01, and their ISO length divided by 2,048 equals that track's program-sector count. They are CDDA extent aliases, not ordinary RIFF WAV files that can be read from Track 01. The inventory records each matching track. `TRACK1`–`TRACK8` map to tracks 02–09; the jingles map to tracks 10–26; `TRACK9` maps to track 27. Cue timing/music usage still needs runtime verification. Copying these ISO logical lengths as PCM byte lengths would be wrong: CDDA has 2,352 sample bytes per sector.

## HQR results

Observed archives retain the familiar LE offset table and `<decoded u32, stored u32, mode u16>` primary-entry header. All eight HQR/IDX containers below end with a table slot equal to EOF; that slot is excluded from resource counts. `CREDITS.HQR` has two additional bytes between its complete offset slots and first entry. The inspector handles both facts rather than counting a sentinel as an asset or assuming every first offset is divisible by four.

Every primary entry decoded to its declared length using stored mode 0 or the LZ-style modes 1/2. All input bytes for each compressed primary payload were consumed; backreferences and output bounds were checked. This is structural compatibility with the documented DOS HQR coding, **not proof that contained graphics/models/scripts have the DOS layout**. Hidden entries/padding after primary entries are recorded but not interpreted.

| Archive | File bytes | Primary entries | Stored payload bytes | Decoded bytes | Largest decoded entry |
|---|---:|---:|---:|---:|---:|
| BUMPER.HQR | 138,456 | 8 | 138,340 | 147,534 | 114,144 |
| CREDITS.HQR | 131,242 | 8 | 131,111 | 270,918 | 198,592 |
| GAME.HQR | 455,157 | 16 | 454,929 | 1,449,494 | 327,998 |
| HOLOMAP.HQR | 52,658 | 9 | 52,528 | 59,788 | 39,708 |
| TEXT.HQR | 239,995 | 140 | 238,031 | 409,778 | 23,311 |
| DE_VOICE/DE_VAX.IDX | 19,524 | 14 | 19,324 | 19,324 | 5,360 |
| EN_VOICE/EN_VAX.IDX | 19,444 | 14 | 19,244 | 19,244 | 5,360 |
| FR_VOICE/FR_VAX.IDX | 19,524 | 14 | 19,324 | 19,324 | 5,360 |

Totals: **223 primary entries, 2,395,404 decoded bytes**, not a simultaneous working set. `GAME.HQR`'s largest entry alone exceeds 256 KiB SH-2 SDRAM by 65,854 bytes. Loading whole archives or trusting a largest-entry allocation is infeasible under the proposed budget.

## Phase 0B scene recovery — measured structure

The earlier unclassified-suffix blocker is resolved at the container and resource-boundary level. The directory is **outside SCENES.BLK**, in decoded `GAME.HQR[10]`: 8,568 bytes = **119 rows × 9 pairs × 8 bytes**. Each little-endian pair is decoded/stored length. Starting from offset zero, round up to a 2,048-byte sector before sections 0 and 3 of each row. This accounts for the complete 43,655,168-byte BLK, including 616 final padding bytes. The opening 47 blocks are scene 0's sample slots, not the scene count. Scene IDs are the recovered directory indices **0–118**; their correspondence to DOS/Jaguar scene IDs is unproven.

[ps1_resources.py](../tools/ps1_resources.py) validates every extent and decodes all **1,071 sections**. Compressed sections use headerless HQR mode 2 with zero to three trailing alignment bytes; uncompressed sections have equal size pairs. Padding values are not required to be zero. All output bounds/backreferences and consumed lengths are checked. The standalone HQR decoder continues to reject unused bytes by default.

| Section | Retail loader use | Recovered structure and dependency evidence |
|---|---|---|
| 0 | Samples | u32 count, u32 sizes, consecutive modified `APp` sample blocks. Preserve zero-size slots (three in scene 36). Codec/rate/loop semantics remain unverified |
| 1 | Isometric bricks | u16 count, 8-byte descriptors, u16 page-count-minus-one, width/height-prefixed indexed pixel pages. Descriptors select page/UV and retain drawing offsets/dimensions. Crop losslessly into individual brick records for ROM dedup |
| 2 | Sprites | Bounded decoded sprite section; retail loader exposes sprite/page counts. Inner format and runtime mutation are not fully catalogued; retain this section intact |
| 3 | Bodies/models | u32 local offset table; every nonempty body starts `3DP!`. Recover individual body bytes/local IDs; full vertex/material/polygon semantics still unknown |
| 4 | Animations | u32 local offset table, individually bounded entries. FIX mappings identify their use; complete key/interpolation/action semantics still unknown |
| 5 | BLK brick libraries | Local offset table; each entry has 3 dimensions plus padding and four bytes per cell. Cell records include collision information and a 1-based atlas-brick ID; validate dimensions and brick bounds |
| 6 | GRP grids/overlays | u16 overlay count followed by count+1 length-prefixed grids. Each grid indexes 4,096 columns with word offsets; columns store first-height/count and u16 cells. Low cell byte selects BLK, high byte its cell. Retain all overlay variants |
| 7 | FIX entity definitions | Local offset table; kind 1 maps generic body IDs to local models, kind 3 generic animation IDs to local animations. Preserve alternatives and optional action records; terminator alignment bytes may be nonzero |
| 8 | SCX scene and scripts | 44-byte header; actor/zone/track-point counts at offsets 36/38/40; fixed 44/24/8-byte records. Actor track/life script lengths delimit sequential streams. Aligned relocation-count/trailer ends exactly at the section boundary |

[ps1_scene.py](../tools/ps1_scene.py) validates all 119 scenes. Scene 0 has **23 actor records (8 flagged as sprites), 31 zones, 43 track points, 16 models, 103 animations, 534 bricks and 4,458 script bytes**. This is static population, not simultaneous visibility or animation. Across the corpus there are **132 distinct scene-body byte strings** and **508 distinct animation byte strings**. Bodies or animations which differ in any byte remain distinct.

The metadata inventory preserves original local slot maps even when identical payloads are deduplicated. Scene-scoped edges connect actors → FIX entries → all mapped model/animation alternatives, grids → BLK libraries → bricks. The full local-section union remains in every independent host pack, including initially unused resources. Do not globalize local-index dependencies merely because two FIX/BLK byte strings hash identically.

**Unresolved:** scenes **4 and 118**, overlay grid 1, each contain **14 distinct cell references** beyond the matching local BLK-cell bounds. The tool records the exact numeric references; it does not discard the grids or invent replacements. Runtime overlay/library selection, script relocation/opcodes, later actor/body changes, source names and full graphics/audio fidelity remain open. See [demanding-scene rankings](WORST_CASE_MEMORY_ANALYSIS.md). Complete semantic closure and target workload peaks are not established by structural recovery.

## Executable static evidence

The supplied PS-X EXE is 585,728 bytes, SHA-256 `0176ef23469c99155433326d4d8aa1965cae361ecdc43d031dc0bbda80ecdd6d`. Its 583,680-byte payload loads at `0x80010000`, entry `0x8002a668`. REA `open_binary` rejected PS-X EXE as an unsupported binary format. A local Capstone MIPS32 little-endian disassembly was used read-only as a fallback; no executable was run. The production recovery tools need only Python's standard library and check the loader instruction signature before applying this layout.

| Static location | Observed implication corroborated by the data |
|---|---|
| `0x80050870` | Directory loader requests `GAME.HQR` entry 10; loop bound 1,071 pairs; nine pairs per scene; sector rounding at pair positions 0/3 |
| `0x8002a978` | Scene loader uses decoded/stored pairs; separates initial three sections from six remaining sections |
| `0x8001f9b8` | LSB-first LZ flags; 12-bit backwards distance plus one, four-bit match length plus three: HQR mode 2 |
| `0x8002b11c` / `0x8002b224` | Body/animation allocations and local offset relocation; corresponding diagnostic strings |
| `0x800533e8` / `0x80053570` | FIX generic body/animation lookup; animation index uses the low byte |
| `0x8005094c`, argument at `0x8005096c` | Inventory loader requests `GAME.HQR[9]` |

`GAME.HQR[9]` contains another length-prefixed mode-2 envelope. Its 31,637 bytes decode to a 56,076-byte local archive containing **28 `3DP!` inventory bodies**, plus a 112-byte index. These are separately inventoried and budgeted. Inventory rendering/modal lifetimes are not implemented. General GAME/HOLOMAP data and all five TEXT language groups are measured; most global semantic IDs remain unknown. No executable, disassembly listing, dialogue, model, pixel or audio payload is committed.

## German and English

Observed speech data: twelve `.VAX` files each for EN, DE and FR (`000`–`010` plus `GAM`) and a fourteen-entry `.IDX` each. Stored VAX totals: **EN 33,503,232 bytes; DE 32,927,744 bytes; FR 28,778,496 bytes**. These are stored bank sizes, not decoded PCM sizes or resident requirements. Headers differ from conventional DOS VOC and stock VAG magic; sample decode, rates, loop/end markers and IDX offset units remain open.

All 70 TEXT.HQR ID/offset pairs validate with the DOS LBA1 structural rule: 16-bit IDs, monotonic 16-bit offsets and in-bank endpoints. Five 28-entry groups total 80,525 / 82,402 / 87,536 / 80,455 / 78,860 decoded bytes respectively. The [pinned TwinE language table](https://github.com/scummvm/scummvm/blob/0e22aca50de3b8d0e394414307b5744dd2bb5b58/engines/twine/twine.h#L58) orders English/French/German/Spanish/Italian, and local language-marker checks corroborate that order. Treat the ordering as a strongly supported interpretation pending representative full text/control-code comparison. Only selected banks need residency; German group 2's 87,536 bytes is not a proposed permanent text buffer. Glyph encoding, umlauts/ß, line wrapping and speech-to-text ID mapping need corpus tests. Dialogue contents are not in Git.

## DOS comparison and required conversion

The comparison is against [pinned DOS parser source](UPSTREAM_ANALYSIS.md), not byte-identical DOS media: none was locally supplied. Shared HQR coding and the validated text ID/offset structure are positive evidence. Retail SCENES.BLK, VAX speech, STR movies and CDDA aliases are material differences. The new `psx-lba` project explicitly uses DOS assets and ignores the retail console port, so it supplies no missing retail adapter.

Conversion is required at least for target memory packing, alignment/endian-safe records, 320×224 view preparation, audio and movies. Models/scripts may permit semantic reuse after their retail representation is located; no complete PS1→DOS converter exists here. Keep retail PS1 as the preferred investigation path and DOS as a future optional adapter. Do not silently substitute DOS data for an unimplemented PS1 backend.

Next experiments: resolve the two overlay-reference cases against the retail loader/runtime; validate scripts/relocations and model/animation semantics; compare representative decoded scene state/images against the retail game. The format is now useful for measured packing and structural rankings, while PS1 support remains incomplete at the semantic/runtime level.

### Value of an additional DOS/GOG corpus

No DOS/GOG game data was present locally. A legally obtained original DOS/classic installation would add an independently indexed BODY/ANIM/FILE3D/grid/brick/script corpus supported by the pinned TwinE and Jaguar parsers. It would help compare normalized model geometry, animation keys, collision shapes and script behavior, and provide a host rendering oracle. The observed 132 distinct PS1 scene bodies matching the Jaguar-reported DOS count is a reason to compare, not proof of byte or semantic identity. The PS1 directory has 119 rows versus the Jaguar packer's reported 120 scenes; map scenes by content/state before comparing indices.

Use DOS as an **additional reference adapter** with separate input hashes and cross-edition mapping. It cannot resolve PS1 CDDA/VAX/STR behavior by substitution, validate the 28 unresolved overlay reference occurrences, or pass the PS1 compatibility gate automatically. No acquisition, purchase or game download was performed. Continue PS1 recovery even if a DOS corpus is later supplied.

## Reproduction and limits

Run `make test` without game data, then `make inventory` with the original CUE/BIN siblings under `original/`. The command only reads originals and writes metadata to ignored `build/original-inventory.json`; output inside the input directory is refused. The original committed inventory preserves the Phase 0 snapshot; the current inspector clarifies its limited BLK scope in the limitation text. File/entry hashes and sizes should match that snapshot for this input. An alternate input will naturally have different hashes. Use the Phase 0B outputs for current scene analysis.

The legacy `inspect_original.py` inspection scope remains: separate-file MODE1/2352 or MODE2/2352 CUE data starting at file INDEX 01 zero, ordinary ISO9660 records, primary HQR entries and the leading SCENES sample table. Shared-file CUE layouts, Form 2 decoding, EDC/ECC, hidden entries, physical pressing authentication and runtime content correctness are outside this tool's coverage. Reports explicitly retain unsupported extents and unknown sizes; they are not zero-sized resources or successful conversions.

For the new measurements run `make phase0b`. It writes metadata and optionally the derived independent packs under ignored `build/phase0b/`, outside originals. See [Phase 0B](PHASE_0B_REPORT.md) for reproduction and the exact boundary between measured resource bytes and estimated target residency. New tools currently recognize the supplied SLES-00698 loader; other revisions fail closed instead of guessing.
