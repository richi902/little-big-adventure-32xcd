# Cartridge resource budget

Analysis date: 2026-12-10. Primary deployment is a 32X cartridge plus Mega-CD Mode 1, with no expansion as the diagnostic baseline and qualified external RAM optional. Physical ROM maximum is 4 MiB; the used cap is **3,584 KiB**, with **512 KiB reserved**. The simulator also applies the same 512 KiB reserve to 2/3 MiB comparisons, giving 1,536/2,560 KiB usable envelopes. This is a conservative comparison policy.

## Measured resource candidates

The supplied PS1 corpus yields the following distinct category/content payloads. Normalized bricks preserve drawing offsets/dimensions and exact indexed pixels, omitting atlas placement. Inventory includes 28 individually recovered bodies, not just its nested compressed envelope. Five TEXT language groups are retained; EN/DE-only selection is a possible further reduction. Global resources are measured GAME/HOLOMAP entries, with semantic IDs still partly unknown. BUMPER/CREDITS presentation data and all three voice IDX archives are also inventoried, at lower CD-oriented priorities; their modal/playback lifetimes remain open.

| Category | Distinct payloads | Decoded/repacked bytes | zlib-9 bytes | Bytes before content dedup |
| --- | --- | --- | --- | --- |
| models | 132 | 649,856 | 309,153 | 14,604,532 |
| animations | 508 | 436,304 | 94,570 | 13,106,936 |
| brick_textures | 10892 | 2,444,776 | 1,171,461 | 8,721,547 |
| global | 23 | 1,469,077 | 378,288 | 1,469,077 |
| inventory | 28 | 55,964 | 26,532 | 55,964 |
| dialogue | 85 | 401,636 | 187,595 | 409,778 |

The initial hero entity's alternatives identify **7 body byte strings (59,168 bytes)** and **38 animations (48,528 bytes)**. Their compressed payload sizes are 27,741 and 10,655 bytes. Actor zero is the hero-slot candidate in the loader; runtime behavior/appearance changes remain to be corroborated. All 132 scene models receive high priority, so additional hero variants are not excluded from the mixed 4 MiB candidate. The remaining 125 model byte strings occupy 590,688 bytes; this is a shared/NPC candidate set, not a fully named character catalog.

Bricks occurring in at least **8 distinct scene packs** are classified as frequent: **1,376 payloads, 312,749 raw bytes** before alignment. Presence is measured; actual access frequency is unknown. The threshold is a tunable estimate. Every resource retains its hash, original local slot mappings and scene membership in the [resource inventory](research/phase0b-resource-inventory.json).

Across all catalogued categories, content dedup reduces 68,604,060 logical decoded/repacked bytes to 10,514,615 distinct category/content bytes. These totals include global/text data, source-compressed audio payloads and local index records; they are neither cartridge size nor a resident working set. Equal payloads across different categories can also share physical ROM offsets. Scene-dependent index relationships stay in each scene's slot map.

## Simulator and policy

[cartridge_pack.py](../tools/cartridge_pack.py) implements deterministic greedy admission with SHA-256 deduplication, 16-byte payload alignment, a 64-byte container metadata allowance and 64 bytes per selected logical directory entry. It includes a **256 KiB estimated native code/constants/bootstrap/header/load-image reservation**. This reservation is not a measured linked executable and is not borrowed from the 512 KiB future reserve. The 64-byte metadata allowance is not a Sega boot header; no bootable cartridge image is claimed.

Priority is native code reservation, hero bodies/animations, shared scene models, frequent bricks, global resources, inventory, dialogue, other animations, resource indices/entities, then less-reused bricks/libraries and remaining scene/audio data. Within a group, prefer scene reuse and reload bytes saved per ROM byte. This policy is reproducible and is not an optimal knapsack solver. A larger cartridge can admit a large high-priority resource that a smaller cartridge skipped, so selected-entry counts need not increase monotonically.

`direct` uses raw bytes; `compressed` uses measured zlib-9 unless raw is smaller; `mixed` keeps scene models/bricks raw and compresses the other categories when beneficial. Compressed bytes do not become directly addressable decoded objects. The production 32X/Sub decoder, streaming API, endian conversion and bus timing are unimplemented. Host compression ratios establish storage alternatives only.

## Measured layout arithmetic with estimated engine reservation

| MiB physical | Policy | Bytes used | KiB used | Selected payloads | Physical bytes unused |
| --- | --- | --- | --- | --- | --- |
| 2 | direct | 1,572,832 | 1535.97 | 1580 | 524,320 |
| 2 | compressed | 1,572,864 | 1536.00 | 2206 | 524,288 |
| 2 | mixed | 1,572,848 | 1535.98 | 1573 | 524,304 |
| 3 | direct | 2,621,440 | 2560.00 | 1569 | 524,288 |
| 3 | compressed | 2,621,408 | 2559.97 | 7877 | 524,320 |
| 3 | mixed | 2,621,440 | 2560.00 | 4287 | 524,288 |
| 4 | direct | 3,670,000 | 3583.98 | 2062 | 524,304 |
| 4 | compressed | 3,670,016 | 3584.00 | 14471 | 524,288 |
| 4 | mixed | 3,670,016 | 3584.00 | 8156 | 524,288 |

The mixed 4 MiB layout uses **3,670,016 bytes**, includes **all 132 scene models, all 508 animations, all 28 inventory bodies, all 23 catalogued globals and all 85 distinct dialogue payloads**. It selects 5,815 normalized bricks, including every frequent brick. Directory cost is **521,984 bytes**; it is included, not hidden. The full machine-readable [packing summary](research/phase0b-packing-summary.json) includes all category totals. Full selected IDs/offsets and rejected IDs are regenerated under `build/phase0b/cartridge-layouts.json`.

The 4 MiB compressed policy admits substantially more payloads but requires decoder/cache residency. The mixed policy spends more ROM to permit immutable model/brick reads by an SH-2. Raw selection alone does not prove a usable consumer: the retail `3DP!` layout and little-endian fields still require a validated target reader or offline conversion. **Sub-68k cannot directly access cartridge resources**; Sub-owned data remains copied/cached with counted transfers. Engine code, constants, hot-copy size and final native directories are unknown until a linked diagnostic exists. Increasing those costs must rerun admission and memory simulation.

Every scene pack keeps its full local resource union on CD, so smaller cartridges affect optional ROM acceleration rather than removing gameplay assets. Missing resources never count as zero bytes. Independently versioned CD fallback and a resident retry UI remain necessary. The optional pure-CD target needs a separate code-residency and resource-access proof.

## Reproduction

Run `make phase0b` with the supplied original disc. `make packing` repeats all nine comparisons from the generated inventory. Tests cover hard capacity boundaries, reserve enforcement, alignment/directory costs, deduplication, priority and unknown/malformed sizes. No target code or proprietary assets are emitted into tracked files.
