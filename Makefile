PYTHON ?= python

.PHONY: frames natural_eval human_eval bootstrap validate_taxonomy validate_frames coding_sheet lint test

frames:
	$(PYTHON) -m cogobs.cli frames

natural_eval:
	$(PYTHON) -m cogobs.cli natural-eval

human_eval:
	$(PYTHON) -m cogobs.cli human-eval

bootstrap:
	$(PYTHON) -m cogobs.cli bootstrap

validate_taxonomy:
	$(PYTHON) tools/validate_taxonomy.py

validate_frames:
	$(PYTHON) tools/validate_frames.py

coding_sheet:
	$(PYTHON) tools/make_coding_sheet.py

lint:
	ruff check src tools tests

test:
	pytest -q
