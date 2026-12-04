PYTHON ?= python

DOCUMENTS ?= data/documents.jsonl
SEEDS ?= data/seed_corpus.jsonl
L1_UNITS ?= data/l1_units.jsonl
L1_DUPLICATES ?= reports/duplicates.json
CASCADE_OUTPUT ?= data/l1_instances.jsonl
L3_INPUT ?= data/l1_instances.jsonl
L3_OUTPUT ?= data/l3_edges.json
ALPHA_INPUT ?= data/alpha_units.jsonl
ALPHA_OUTPUT ?= reports/alpha.json
SWEEP_INPUT ?= data/gold_cascade.csv
SWEEP_OUTPUT ?= reports/threshold_sweep.json

.PHONY: frames natural_eval human_eval bootstrap validate_taxonomy validate_frames coding_sheet lint test run_l1 run_cascade run_l3 alpha_eval threshold_sweep triage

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

run_l1:
	$(PYTHON) tools/run_l1.py --input $(DOCUMENTS) --units-output $(L1_UNITS) --duplicates-output $(L1_DUPLICATES)

run_cascade:
	$(PYTHON) tools/run_cascade.py --documents $(L1_UNITS) --seeds $(SEEDS) --output $(CASCADE_OUTPUT)

run_l3:
	$(PYTHON) tools/run_l3.py --input $(L3_INPUT) --output $(L3_OUTPUT)

alpha_eval:
	$(PYTHON) tools/alpha_eval.py --input $(ALPHA_INPUT) --output $(ALPHA_OUTPUT)

threshold_sweep:
	$(PYTHON) tools/sweep_thresholds.py --input $(SWEEP_INPUT) --output $(SWEEP_OUTPUT)

triage:
	$(PYTHON) tools/triage.py --queue-size $(QUEUE_SIZE)
