PYTHON ?= python

DOCUMENTS ?= data/documents.jsonl
SEEDS ?= data/seed_corpus.jsonl
CALIBRATION ?= data/calibration.json
CALIBRATION_PAIRS ?= data/calibration_pairs.json
CALIBRATION_REPORT ?= reports/calibration_fit.json
L1_UNITS ?= data/l1_units.jsonl
L1_INSTANCES ?= data/l1_instances.jsonl
L1_READY ?= reports/l1_ready.json
MEDIA_MAP ?= data/media_map.json
CASCADE_OUTPUT ?= data/l1_instances.jsonl
L3_INPUT ?= data/l1_instances.jsonl
L3_OUTPUT ?= data/l3_edges.json
ALPHA_INPUT ?= data/alpha_units.jsonl
ALPHA_OUTPUT ?= reports/alpha.json
SWEEP_INPUT ?= data/gold_cascade.csv
SWEEP_OUTPUT ?= reports/threshold_sweep.json
CODING_PACK ?= data/coding_pack.csv
DEFINITION_SHEET ?= data/definitions.csv
CODER_PACK_INPUT ?= data/documents_synth.jsonl
CODER_PACK_DIR ?= pack
CODERS_PER_LANG ?= 3
CODER_RETURNS_DIR ?= $(CODER_PACK_DIR)/returns
CALIBRATION_SHEETS ?= $(wildcard $(CODER_RETURNS_DIR)/calib_*.csv)
MAIN_CODER_SHEETS ?= $(wildcard $(CODER_RETURNS_DIR)/main_*.csv)
N ?= 1000

.PHONY: frames natural_eval human_eval bootstrap validate_taxonomy validate_frames coding_sheet lint test l1 l1-media run_l1 run_cascade run_l3 cascade l3 l4 l5-map l5-profile l5-influence l5-protection l5-autonomy exposure-template e-chain brief media font negative negatives fpcheck fp-rate pgvector process-review process-ingest stages predict ledger-report alpha_eval close_gates gates threshold_sweep triage coding_pack definition_sheet coder_pack report_pack pack-report backend-doctor backend-mock backend-real budget check_calibration ingest_coding adjudicate build_gold_coding pack calib-check ingest fit_calibration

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

l1:
	mkdir -p reports && $(PYTHON) tools/run_l1.py data/documents_synth.jsonl && $(PYTHON) tools/link_units.py

l1-media:
	mkdir -p reports && $(PYTHON) tools/run_l1.py data/documents_synth.jsonl --media

run_l1:
	$(PYTHON) tools/run_l1.py --input $(DOCUMENTS) --media $(MEDIA_MAP) --units-output $(L1_UNITS) --instances-output $(L1_INSTANCES) --report $(L1_READY)

run_cascade:
	$(PYTHON) tools/run_cascade.py --documents $(L1_UNITS) --seeds $(SEEDS) --calibration $(CALIBRATION) --output $(CASCADE_OUTPUT)

negative:
	$(PYTHON) tools/gen_negative.py

negatives: negative

fpcheck: negative cascade
	mkdir -p reports && $(PYTHON) tools/run_cascade.py data/documents_synth.jsonl data/documents_negatives.jsonl
	$(PYTHON) tools/fp_rate.py

fp-rate:
	mkdir -p reports && $(PYTHON) tools/fp_rate.py

pgvector:
	$(PYTHON) tools/check_pgvector.py

fit_calibration:
	$(PYTHON) tools/fit_calibration.py --input $(CALIBRATION_PAIRS) --output $(CALIBRATION) --report $(CALIBRATION_REPORT)

run_l3:
	$(PYTHON) tools/run_l3.py --input $(L3_INPUT) --output $(L3_OUTPUT)

cascade: run_cascade

l3: cascade
	$(MAKE) run_l3

l4: l3 cascade
	mkdir -p reports && $(PYTHON) tools/run_l4.py --edges $(L3_OUTPUT) --cascade $(CASCADE_OUTPUT) --documents $(DOCUMENTS) --strict

l5-map: l4
	mkdir -p reports && $(PYTHON) tools/run_l5_map.py

l5-profile: l4
	mkdir -p reports && $(PYTHON) tools/run_l5_profile.py || true

l5-influence: l4
	mkdir -p reports && $(PYTHON) tools/run_l5_influence.py || true

l5-protection: l4
	mkdir -p reports && $(PYTHON) tools/run_l5_protection.py || true

l5-autonomy: l4
	mkdir -p reports && $(PYTHON) tools/run_l5_autonomy.py || true

exposure-template: l4
	$(PYTHON) tools/exposure_template.py

e-chain: l4
	mkdir -p reports && $(PYTHON) tools/e_chain.py

brief:
	mkdir -p reports && $(PYTHON) tools/ops_brief.py || true

font:
	$(PYTHON) tools/fetch_font.py || true

media: font
	$(PYTHON) tools/gen_media.py

process-review:
	$(PYTHON) tools/review_process_map.py

process-ingest:
	$(PYTHON) tools/review_process_map.py --ingest

stages:
	$(PYTHON) tools/trap_stages.py

predict: l4
	$(PYTHON) tools/predict.py --auto

ledger-report:
	mkdir -p reports && $(PYTHON) tools/ledger_report.py

alpha_eval:
	$(PYTHON) tools/alpha_eval.py --input $(ALPHA_INPUT) --output $(ALPHA_OUTPUT)

close_gates:
	$(PYTHON) tools/close_gates.py --items $(CODER_PACK_DIR)/items.csv --input data/coding_main.csv --output $(ALPHA_OUTPUT)

gates: close_gates
	$(PYTHON) tools/decide_gates.py --output data/gates.json

threshold_sweep:
	$(PYTHON) tools/sweep_thresholds.py --input $(SWEEP_INPUT) --output $(SWEEP_OUTPUT)

triage:
	$(PYTHON) tools/triage.py --queue-size $(QUEUE_SIZE)

coding_pack:
	$(PYTHON) tools/make_coding_pack.py --input $(DOCUMENTS) --output $(CODING_PACK)

definition_sheet:
	$(PYTHON) tools/make_definition_sheet.py --output $(DEFINITION_SHEET)

coder_pack:
	$(PYTHON) tools/make_coder_pack.py --input $(CODER_PACK_INPUT) --output-dir $(CODER_PACK_DIR) --coders-per-lang $(CODERS_PER_LANG)

report_pack:
	$(PYTHON) tools/report_pack.py --items $(CODER_PACK_DIR)/items.csv --returns $(CODER_RETURNS_DIR) --registry $(CODER_PACK_DIR)/coders.csv --passed data/calib_passed.json --output reports/pack_status.json --slots-per-lang $(CODERS_PER_LANG)

pack-report: report_pack

backend-doctor:
	$(PYTHON) tools/backend_doctor.py

backend-mock:
	$(PYTHON) tools/switch_backend.py mock

backend-real:
	$(PYTHON) tools/switch_backend.py real

budget:
	$(PYTHON) tools/budget.py $(N)

check_calibration:
	$(PYTHON) tools/check_calibration.py --key $(CODER_PACK_DIR)/calib_key.csv $(CALIBRATION_SHEETS)

ingest_coding:
	$(PYTHON) tools/ingest_coding.py --items $(CODER_PACK_DIR)/items.csv --passed data/calib_passed.json $(MAIN_CODER_SHEETS)

adjudicate:
	$(PYTHON) tools/adjudicate.py --input data/coding_main.csv --output data/adjudication.csv

build_gold_coding:
	$(PYTHON) tools/build_gold_coding.py --input data/adjudication.csv --output data/coding_gold.json

pack: coder_pack

calib-check: check_calibration

ingest: ingest_coding
