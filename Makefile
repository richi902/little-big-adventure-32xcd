PYTHON ?= python3
CUE ?= original

.PHONY: help test inventory toolchain phase0b packing memory
help:
	@echo 'Phase 0B tools and Phase 1 synthetic diagnostics.'
	@echo 'make test       synthetic format/parser tests; no original data needed'
	@echo 'make inventory  read original/*.cue; metadata -> build/original-inventory.json'
	@echo '                override CUE="path with spaces/disc.cue" if needed'
	@echo 'make toolchain  report available development tools'
	@echo 'make phase0b    recover119 retail scenes; packing/memory reports and local packs'
	@echo 'make packing    repeat cartridge policy comparison from generated inventory'
	@echo 'make memory     repeat full scene lifetime simulation from generated inventory'
	@echo 'make phase1 BOOT_BLOCK=...   build private synthetic cartridge and BIN/CUE'
	@echo 'make phase1-memory           simulate six optional external-memory profiles'
	@echo 'make phase1-emulator PICODRIVE=...   exercise cartridge diagnostics'

test:
	$(PYTHON) -m unittest discover -s tests -v

inventory:
	$(PYTHON) tools/inspect_original.py "$(CUE)" --output build/original-inventory.json

toolchain:
	$(PYTHON) tools/check_toolchain.py

phase0b:
	$(PYTHON) tools/phase0b.py --write-scene-packs

packing:
	$(PYTHON) tools/cartridge_pack.py --inventory build/phase0b/resource-inventory.json --output build/phase0b/cartridge-layouts.json

memory:
	$(PYTHON) tools/scene_memory.py --inventory build/phase0b/resource-inventory.json --profile configs/scene_memory_raw.json --output build/phase0b/memory-full.json

# Phase 1 builds use only synthetic payloads and an explicitly supplied platform
# security block. No EverDrive register access or external RAM driver is linked.
.PHONY: phase1 phase1-memory phase1-catalog phase1-emulator phase1-toolchain
phase1:
	@test -n "$(BOOT_BLOCK)" || (echo 'Set BOOT_BLOCK to the private qualified 32X boot input'; exit 1)
	$(PYTHON) tools/phase1/build.py --boot-block "$(BOOT_BLOCK)"

phase1-memory:
	$(PYTHON) tools/phase1/memory_profiles.py

phase1-catalog:
	$(PYTHON) tools/phase1/resource_catalog.py

phase1-emulator:
	@test -n "$(PICODRIVE)" || (echo 'Set PICODRIVE to the pinned external PicoDrive checkout'; exit 1)
	$(PYTHON) tools/phase1/emulate.py --core "$(PICODRIVE)" --tests 2 3 6 11 12 13 14 8

phase1-toolchain:
	tools/phase1/bootstrap_toolchain.sh
