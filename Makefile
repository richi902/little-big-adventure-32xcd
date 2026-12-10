PYTHON ?= python3
CUE ?= original

.PHONY: help test inventory toolchain phase0b packing memory
help:
	@echo 'Phase 0 host tools (no console image is implemented).'
	@echo 'make test       synthetic format/parser tests; no original data needed'
	@echo 'make inventory  read original/*.cue; metadata -> build/original-inventory.json'
	@echo '                override CUE="path with spaces/disc.cue" if needed'
	@echo 'make toolchain  report available development tools'
	@echo 'make phase0b    recover119 retail scenes; packing/memory reports and local packs'
	@echo 'make packing    repeat cartridge policy comparison from generated inventory'
	@echo 'make memory     repeat full scene lifetime simulation from generated inventory'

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
