PYTHON ?= python3
CUE ?= original

.PHONY: help test inventory toolchain
help:
	@echo 'Phase 0 host tools (no console image is implemented).'
	@echo 'make test       synthetic format/parser tests; no original data needed'
	@echo 'make inventory  read original/*.cue; metadata -> build/original-inventory.json'
	@echo '                override CUE="path with spaces/disc.cue" if needed'
	@echo 'make toolchain  report available development tools'

test:
	$(PYTHON) -m unittest discover -s tests -v

inventory:
	$(PYTHON) tools/inspect_original.py "$(CUE)" --output build/original-inventory.json

toolchain:
	$(PYTHON) tools/check_toolchain.py
