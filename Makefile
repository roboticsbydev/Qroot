.PHONY: test lint submodules inspect

FREECAD_PY ?= "C:/Program Files/FreeCAD 1.1/bin/python.exe"

submodules:
	git submodule update --init --depth 1 upstream/Open_Duck_Mini_Runtime

test:
	python -m pytest -q qroot_link/tests tests

lint:
	ruff check .
	shellcheck robot/*.sh tools/*.sh training/*.sh

# pre-print check of every part in cad_parts/print_manifest.yaml -> docs/print_inspection.md
inspect:
	$(FREECAD_PY) tools/print_inspect.py
