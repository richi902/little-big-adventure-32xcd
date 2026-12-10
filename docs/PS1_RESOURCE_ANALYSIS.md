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

## Scene, graphics, model, script and animation coverage

| Category | Observed evidence | Compatibility decision |
|---|---|---|
| General graphics/UI/holomap | Named GAME/BUMPER/CREDITS/HOLOMAP HQR files decode; internal asset IDs not semantically catalogued | Need image/palette/font and holomap parser validation; a filename is insufficient |
| Scenes/maps/bricks/collision | `SCENES.BLK`, 43,655,168 bytes; different packaging from separate DOS scene/grid/brick archives | Retail adapter required; actual scene index and collision representation unresolved |
| Models/animation/entity definitions | No separate DOS-style BODY/ANIM/FILE3D archives in this filesystem | Likely in bundled data, but location/layout not verified; no DOS-equivalence claim |
| Life/move scripts | No separately identified script archive | Recover scene container boundaries and opcode streams before declaring parser compatibility |
| Dialogue | TEXT.HQR has 70 valid ID/text-offset pairs, arranged as five groups of fourteen | DOS-style pair structure validated; full ID/control-code semantics still to test |
| Sound effects | Leading SCENES.BLK section has count 47, a 192-byte size table and 47 consecutive blocks | Modified sample-header family observed; codec interpretation requires verification |
| Speech | EN/DE/FR VAX banks and HQR-structured IDX directories | Retail-specific indexing/header conversion required; not DOS VOX/VOC playback support |
| Music/jingles | 26 CUE audio program areas match all 26 ISO aliases | CDDA samples available; cue/loop mapping and drive scheduling unresolved |
| Movies | 24 STR files, XA Form 2 and sampled standard STR signatures | Offline decode/transcode or a measured native decoder required; no MDEC on 32X |

For `SCENES.BLK`, summing the first 47 sizes locates all 47 matching `APp` header suffixes at the predicted cumulative boundaries. Blocks occupy 240,848 bytes after the 192-byte table. Their LE header payload field is 48 bytes smaller than each block. This supports a 48-byte modified PS1 sample header hypothesis; it does not establish a standard VAG header or decoded sound. The remaining **43,414,128 bytes starting at offset 241,040 are unclassified**. Do not mistake the opening count of 47 sound blocks for a verified scene count. No decompressed-size estimate for that suffix is defensible yet.

No native executable was decompiled or executed. The REA workflow informed evidence classification and research delegation; this disc-format inventory uses the repository's explicit bounded parser. No unsupported PS-X EXE disassembler route was assumed.

**Feasibility limitation:** these unidentified scene/model/animation/script payloads prevent a complete all-scene dependency inventory, simultaneous animated-character maximum, original polygon-count inventory and regional loading/decompression peak assessment. No most-demanding PS1 scene IDs can yet be substantiated. The [mandatory feasibility gate](FEASIBILITY_GATE.md) therefore remains not passed and blocks full gameplay implementation. The [Jaguar reference](JAGUAR_REFERENCE.md) uses DOS/GOG archives; its 120-scene packing and reported model counts do not resolve this edition's format or memory requirements.

## German and English

Observed speech data: twelve `.VAX` files each for EN, DE and FR (`000`–`010` plus `GAM`) and a fourteen-entry `.IDX` each. Stored VAX totals: **EN 33,503,232 bytes; DE 32,927,744 bytes; FR 28,778,496 bytes**. These are stored bank sizes, not decoded PCM sizes or resident requirements. Headers differ from conventional DOS VOC and stock VAG magic; sample decode, rates, loop/end markers and IDX offset units remain open.

All 70 TEXT.HQR ID/offset pairs validate with the DOS LBA1 structural rule: 16-bit IDs, monotonic 16-bit offsets and in-bank endpoints. Five 28-entry groups total 80,525 / 82,402 / 87,536 / 80,455 / 78,860 decoded bytes respectively. The [pinned TwinE language table](https://github.com/scummvm/scummvm/blob/0e22aca50de3b8d0e394414307b5744dd2bb5b58/engines/twine/twine.h#L58) orders English/French/German/Spanish/Italian, and local language-marker checks corroborate that order. Treat the ordering as a strongly supported interpretation pending representative full text/control-code comparison. Only selected banks need residency; German group 2's 87,536 bytes is not a proposed permanent text buffer. Glyph encoding, umlauts/ß, line wrapping and speech-to-text ID mapping need corpus tests. Dialogue contents are not in Git.

## DOS comparison and required conversion

The comparison is against [pinned DOS parser source](UPSTREAM_ANALYSIS.md), not byte-identical DOS media: none was locally supplied. Shared HQR coding and the validated text ID/offset structure are positive evidence. Retail SCENES.BLK, VAX speech, STR movies and CDDA aliases are material differences. The new `psx-lba` project explicitly uses DOS assets and ignores the retail console port, so it supplies no missing retail adapter.

Conversion is required at least for target memory packing, alignment/endian-safe records, 320×224 view preparation, audio and movies. Models/scripts may permit semantic reuse after their retail representation is located; no complete PS1→DOS converter exists here. Keep retail PS1 as the preferred investigation path and DOS as a future optional adapter. Do not silently substitute DOS data for an unimplemented PS1 backend.

Next resource experiment: identify SCENES.BLK's scene directory from executable load-call references or a validated existing format tool; bound all section sizes; identify one prison scene's grid, bricks, actors, models, animation and scripts; compare its host rendering/state to the retail game. Then enumerate all-scene maxima and audio IDs. Revision matching and a lawfully supplied DOS comparison corpus remain open, independent of hardware boot diagnostics.

## Reproduction and limits

Run `make test` without game data, then `make inventory` with the original CUE/BIN siblings under `original/`. The command only reads originals and writes metadata to ignored `build/original-inventory.json`; output inside the input directory is refused. Compare it byte-for-byte with the committed research inventory for this exact input. An alternate input will naturally have different hashes.

Supported inspection scope: separate-file MODE1/2352 or MODE2/2352 CUE data starting at file INDEX 01 zero, ordinary ISO9660 records, primary HQR entries and the leading SCENES sample table. Shared-file CUE layouts, Form 2 decoding, EDC/ECC, hidden entries, physical pressing authentication and runtime content correctness are outside this tool's coverage. Reports explicitly retain unsupported extents and unknown sizes; they are not zero-sized resources or successful conversions.
