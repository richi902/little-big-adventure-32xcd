# Optional external cartridge RAM

Phase 1 permits subsequently qualified external cartridge RAM. **The diagnostic executable does not access it and the default remains 0 bytes.** The separate EverDrive qualification project owns register, mapping, reset, persistence, simultaneous 32X/CD access and electrical/hardware validation. No EverDrive register constants or speculative driver are introduced here.

| Simulated writable capacity | Separate boot/code allocation | Total modeled backing |
|---:|---:|---:|
| 0 | 4 MiB | 4 MiB |
| 512 KiB | 4 MiB | 4.5 MiB |
| 1 MiB | 4 MiB | 5 MiB |
| 2 MiB | 4 MiB | 6 MiB |
| 4 MiB | 4 MiB | 8 MiB |
| 7 MiB | **1 MiB** | **8 MiB** |

These are hypothetical partitions, not a declaration that these memory devices/mappings exist. “Boot/code allocation” is preserved cartridge storage; it need not be a separate immutable ROM chip. In particular **4 MiB immutable ROM plus 7 MiB writable RAM is not modeled**. Any mapping that overlays boot storage must prove that code, headers, vectors, lookup data and fallback/recovery services remain available. The shipped 256 KiB cartridge fits the existing 4 MiB compatibility ceiling in every case; the image never enables expansion.

`configs/scene_memory_external_*k.json` extend the Phase 0B raw lifetime model. Nonzero profiles place cold models, animation sources, bricks, sprites and samples in a distinct `external_cartridge_ram` store and reserve an additional 8 KiB SH-2 consumer ingress. Grids/libraries remain in Program RAM. All direct-ROM bypass selections are cleared. Complete scene eviction, decoder history, input/output overlap, separate Word/Main staging and all original regional caps remain enforced. This is placement arithmetic, with estimated consumer scratch; it proves neither an accessible address nor a viable working-set schedule.

Run `make phase1-memory` to repeat all six profiles against the checked-in 119-scene metadata without opening original assets. Add `--full-trace` to `tools/phase1/memory_profiles.py` for full allocation/free traces. The normal compact reports retain every scene and peak plus the event count. `make phase1-catalog` creates a deterministic wire-ID to original Phase 0B string-ID mapping, leaving locations unassigned until a real pack layout supplies them.

The known external peak is 878,782 bytes for this particular raw placement. 512 KiB exceeds capacity; 1 MiB and larger accommodate that known external subset. Other modeled maxima with expansion are 141,244 SH-2, 337,335 Program, 180,224 Word and 40,960 Main bytes. Without expansion the raw maxima are 562,988 SH-2 and 733,065 Program bytes. These figures retain Phase 0B's unresolved semantics/target representations and estimated code/working state. They do not pass the feasibility gate or supersede the bounded-cache comparison.

`src/common/resource.h` uses a numeric ID, explicit store, store-relative offset, bounded length and generation. `resource_begin` validates both physical stores and rejects overlaps; `resource_step` moves a bounded scratch chunk and rejects stale generations before use. Backends may refuse ownership, return busy, or be disabled. A busy callback must not retain the caller's scratch pointer; a device driver owns its asynchronous staging separately. Generation changes cancel old requests on the next service call; callers drain/cancel actual DMA before reusing its physical destination.

`resource_memory.c` binds one CPU-visible window with a capacity and ownership predicate. It can represent ROM, local SDRAM, a currently owned Word RAM window, or a halted/banked Program RAM window. A CPU must never bind a window it cannot address. `resource_sector.c` supplies a bounded sector-service adapter with caller-owned 2 KiB staging and cross-sector slicing; CD requires an actual device read callback, not a CD pointer. The host test binds six separate synthetic arrays, including a disabled-by-default external backend. The target uses a Word RAM backend for its bounded Main read. No allocator combines these stores into a common heap; no CD or external hardware driver is implied by the enum.

Before enabling an external profile, import a versioned qualification record containing hardware/firmware IDs, permitted CPU access/mappings and widths, bank/window geometry, boot preservation, ownership/arbitration, alignment, verified capacity, timeout/reset behavior and CRC/timing results during simultaneous SH-2/CD activity. Then implement the narrowly scoped backend and rerun memory, resource lifetime, transfer and feasibility checks against that specific qualified profile. Qualification is not a prerequisite for the present no-expansion diagnostic work.
