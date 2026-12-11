# CD loading and streaming strategy

Status: **proposed design**, grounded in manuals and inspected loaders; no bandwidth or drive-latency result has been measured for LBA.

The primary game boots from a 32X cartridge and initializes Mega-CD Mode 1 while both SH-2s remain active. Keep shared code/resources in the cartridge where the [packing comparison](ROM_RESOURCE_BUDGET.md) supports it; CD supplies scene packs and audio. Pure CD boot is an optional separate path. The initial diagnostic baseline uses no external RAM; optional external RAM requires qualification.

## Transfer path to establish first

The conservative path is disc → CDC buffer → Sub-controlled CDC DMA into Word RAM → confirmed RET to Main → Main 68000 CPU writes to 32X DREQ FIFO → SH-2 channel-0 DMA into SDRAM. A resource needed only by the Sub may remain in Program RAM. The Main executes its bridge from work RAM so source memory handoffs do not remove its code. Do not describe the 512 KiB Program RAM or Word RAM as directly addressable SH-2 heap space. A direct or remapped alternative requires an explicit mapping proof and its own benchmark. [Sega Mega-CD Hardware Manual, CDC and mapping](https://manuals.plus/m/567c549856ca677c7dea24a9dbb1e961c413d357e078942336ded8bf9e46e83b.pdf), [Sega 32X Hardware Manual, DREQ and DMA](https://consolemods.org/wiki/images/e/e9/32X_Hardware_Manual_1994_Sega_text.pdf#page=23).

Start in 2M Word RAM mode with one bulk transfer and a single owner at a time. Benchmark 1M banking only after this is reliable: overlapping producer/consumer work may help but halves the per-bank capacity and adds bank state. Any ASIC user shares this same ownership budget. The CDC's internal buffer is not another scene arena.

## Transaction contract

1. Main requests an indexed, bounded extent; Sub validates the request and acknowledges ARM while Main still owns Word RAM.
2. Main completes all consumers of the slot, then grants Word RAM with DMNA. Sub waits for confirmed ownership before touching it.
3. Sub reads the extent, validates sector identity and count, and services its audio deadline between bounded operations. On error, stop the CDC and preserve diagnostic state.
4. Sub disables data output, confirms DMA inactivity, then returns Word RAM with RET. It publishes the matching terminal result.
5. Main checks ownership and matching session/sequence/result, validates exact logical length and CRC, then bridges padded chunks into a reserved SH-2 destination.
6. SH-2 verifies logical byte count and checksum after cache management. Only then publish the asset. Drain all old replies before reusing the slot.

Timeout never grants ownership by assumption. Keep the failed slot quarantined until the producer is idle and the owner is confirmed. Reject stale replies and test sequence wrap. This is a proposed adaptation of the source patterns in SOM `src/cd-main.c:181–291` and `src/cd-sub.c:60–90,118–177,219–259` at revision `0ed60b8e9da7f745f01d8c74f37778191b5a277b`; see [hardware evidence](HARDWARE_ARCHITECTURE.md).

## Offline layout and bounded working sets

Build scene-specific packs from the user's originals: a manifest, deduplicated local model/animation references, grid/brick data, scripts, selected language text, sound metadata and next-scene dependency list. A ROM reference is valid only against the matching cartridge manifest/hash; include a local fallback copy when a pack must be usable independently of that ROM resource selection. Include offscreen gameplay dependencies even when visual data is subdivided. Packs are generated copyrighted resources and remain ignored. Preserve original IDs in conversion metadata and emit source hashes so extraction is auditable.

Use a fixed-endian versioned container with explicit compressed/uncompressed sizes, alignment, limits and checksum per block. Seek to scene packs rather than individual archive entries at runtime. Split any pack larger than a staging arena into independently validated chunks. Place frequently adjacent transitions near each other. Room, building and scene loading screens are explicitly accepted: preserve canonical gameplay state, drain consumers, evict the old scene completely, then admit the next scene's bulk resources. Never require two complete scenes in RAM. Keep the resident loading/error screen and logical snapshot available for retry after failure; reload old resources from CD if necessary.

Prefer foreground loads with bounded memory over seamless transitions. Investigate smaller independently loadable subdivisions with complete cross-boundary gameplay dependencies when a whole scene does not fit. Background streaming is optional unless gameplay fidelity requires it; such a requirement must identify the behavior, worst transfer deadline and memory cost. See the [transition and feasibility contract](FEASIBILITY_GATE.md).

Decompression choices remain open: Sub decompression reduces SH-2 work but may increase FIFO bytes and compete with PCM; SH-2 decompression moves fewer bytes but consumes scarce SDRAM workspace. Compare end-to-end latency and peak memory for both. Never decompress to an unbounded allocation or trust a size field from the original media.

## Throughput and audio constraints

**Arithmetic ceiling, not a measurement:** at 75 sectors/s and 2048 usable bytes per sector, single-speed data delivery is 153,600 bytes/s = 150 KiB/s before seeks, retries and software/bridge cost. A 128 KiB pack would take at least about 0.85 s at that ceiling. This makes predictable scene loads more credible than streaming every visible asset on demand.

A single optical pickup cannot continuously play an unrelated CDDA track and seek to arbitrary data extents. Buffer audio before a data seek or use interleaved/prepacked data audio with a measured refill schedule. PCM can continue playing resident data while a data read proceeds, provided the Sub services refills in time; that is independent of whether the drive can access the desired sectors. Avoid promising seamless music until worst-case seek tests exist. See [audio strategy](AUDIO_STRATEGY.md).

## Reproducible Phase 1 test proposal

Generate deterministic sectors with sector number, length and CRC, including 1/2/4/8/16/32/64 KiB transfers, padded tails and two extents far apart. Build a data-only diagnostic disc with fixed timestamps and a synthetic cartridge diagnostic. Boot the cartridge, initialize Mode 1, then keep both SH-2s and cartridge access active during disc transfers. For each size, run 1,000 transfers through the complete path, record every stage's elapsed timer ticks, CRC and ownership counters, then repeat with PCM playback, both SH-2s active and concurrent ROM reads. Record ownership/mapping changes separately from payload throughput. Require zero corrupt payloads, stale completions and ownership violations; record timing distribution rather than impose an invented MB/s target.

Inject wrong CRC, truncated count, delayed Sub, absent FIFO receiver and stale sequence. Each must reach a bounded error state that still accepts input and preserves the last valid scene/test image. Only tests with stopped producers may reuse the slot. Separate drive absence/disc removal tests from software delays, and record which physical fault cases were actually exercised.
