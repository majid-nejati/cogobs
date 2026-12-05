# CogObs

CogObs is a calibration-first cognitive observatory scaffold. The current
repository contains multilingual text normalization and a small demonstration
taxonomy; it does not include a validated evaluation dataset or a model.

## Setup

```shell
python -m pip install -e ".[dev]"
```

The local embedding server requires the optional dependency:

```shell
python -m pip install -e ".[embed-server]"
python services/embed_server.py
```

The server runs in Hugging Face offline mode; the configured model must already
be available locally.

The local classification server requires its optional dependencies and a
locally available model:

```shell
python -m pip install -e ".[llm-server]"
python services/llm_server.py
```

It also runs in Hugging Face offline mode and binds only to localhost.

Embedding and classification responses are cached locally under `.cache/embed`
and `.cache/llm`. Set `backend.embed_model_id` or `backend.llm_model_id` when
the served model changes; cache keys include these identities.

## Local scaffold commands

- `make bootstrap` checks the development config and taxonomy and writes
  `reports/bootstrap.json`.
- `make frames` expands taxonomy exemplars into `data/frames/frames.jsonl`.
- `make validate_taxonomy` checks taxonomy structure and language exemplars.
- `make validate_frames` validates the generated JSONL frame file.
- `make human_eval` creates `data/coding_sheet.csv` from those frames and
  writes a status report. It does not score annotations and refuses to
  overwrite an existing coding sheet.
- `make natural_eval` writes a `not_configured` report until evaluation data
  and a scoring method are provided.
- `make lint` and `make test` run Ruff and pytest.

The package now includes document deduplication and unit extraction (`cogobs.l1`),
an L2 rules/retrieval/LLM cascade with fail-closed calibration gates
(`cogobs.l2`), temporal co-occurrence analysis (`cogobs.l3`), triage state
helpers (`cogobs.ops`), and calibration, alpha, family, and threshold-sweep
metrics (`cogobs.calib`, `cogobs.eval`). Operational entry points are available
through `make run_l1`, `make run_cascade`, `make run_l3`, `make alpha_eval`, and
`make threshold_sweep`. `make fit_calibration` fits family-language calibration
curves from `data/calibration_pairs.json`, writes `data/calibration.json`, and
reports holdout results to `reports/calibration_fit.json`; cells with fewer
than 20 fit samples are skipped. `make coding_pack` creates a blinded CSV
stratified by taxonomy family and language, while `make definition_sheet` adds taxonomy
definitions and sibling examples. `make coder_pack` creates separate item,
calibration, main, answer-key, definition, and instruction files under
`pack/`; it writes a coder-registry template to `pack/coders.csv`, stores the
private `item_id`→`doc_id` map in `data/pack_map.json`, and refuses to overwrite
existing outputs. Fill the registry with assigned coder IDs before running
`make report_pack`, which writes per-cell completion, per-language coder
coverage, missing registry slots, and calibration status to
`reports/pack_status.json`. Vector labels are intentionally absent from `Task`
and distributed item files. `make check_calibration
CALIBRATION_SHEETS="pack/coder-a.csv pack/coder-b.csv"` writes a score report
and `data/calib_passed.json`; it exits unsuccessfully if no coder passes.
`make ingest_coding MAIN_CODER_SHEETS="pack/coder-a.csv pack/coder-b.csv"`
filters out coders who failed calibration and flags low-agreement coders.
`make adjudicate` creates a protected sheet for disagreements; after entering
the adjudicated labels, `make build_gold_coding` validates and exports the final
gold JSON. `make close_gates` reports nominal alpha by family and language;
cells with fewer than 20 doubly-coded items, fewer than two coders, or undefined
alpha remain `unverified` in the report. This is a family-level agreement
report. `make gates` combines that report with `reports/family_eval.json` when
available and writes family×language gate entries to `data/gates.json`; missing
or unusable evaluation evidence keeps a gate `unverified`. A vector inherits its
family gate for display unless an exact vector-scoped entry is present.
Production acceptance requires an `open` exact vector gate; inherited family
evidence alone is never product-ready. The evaluation support minimum is set by
`config.gates.min_support`; the separate main-coding minimums remain fixed.
The fixed `MIN_UNITS` and `MIN_CODERS` checks are evidence requirements, not
runtime tuning options. Agreement is computed from `data/coding_main.csv`;
adjudicated `data/coding_gold.json` is reserved for training and model evaluation.

The commands that evaluate real data require corresponding user-provided files:
`data/documents.jsonl`, `data/seed_corpus.jsonl`, timestamped L3 documents,
alpha-unit JSONL, or a score CSV. These inputs are not included here. The
repository still has only a one-vector demonstration taxonomy and no validated
evaluation corpus or human annotations; therefore it cannot produce validated
gates or meaningful production results. `run_cascade` requires a valid
`data/calibration.json` artifact. Unfitted family-language cells use identity
calibration, while missing or unverified gates still prevent production
acceptance.
Cascade v4 records visible candidates in `accepted`; only strong candidates
with an exact open vector gate appear in `product_ready`. Closed candidates are
retained as hidden records and their families are listed in `gated_out`.
The downstream `vectors` field mirrors `product_ready`, so family-inherited
labels are never passed to L3. The CLI also writes a per-document summary to
`reports/cascade_summary.json` by default; override it with `--summary`.

The pipeline JSONL schemas are explicit: source documents use `id`, `lang`,
and `text` (optionally `timestamp`); coding-pack documents also need a
`vectors` list and may use either `body` or `text`; seed rows use `lang`,
`text`, and `vector_id`; L3 records use `id`, timezone-aware `timestamp`, and
a `vectors` list; alpha rows use a `labels` list. Gate entries may be keyed by
`family|lang` or `vector|lang` and include `alpha`, `support`, and a two-value
`ci` interval. A gate is open only when alpha and its lower confidence bound
meet `config.gates.alpha_min`, support is sufficient, and the evaluation report
marks the cell usable.

Calibration pairs are a JSON object keyed by `family|lang`; each cell contains
separate `fit` and `holdout` lists of `[raw_score, label]` pairs. The report
includes total `holdout_n`, per-cell and aggregate Brier scores for calibrated
and raw predictions, plus fitted and skipped cells. `make fit_calibration` fits
a curve only when the cell has at least 20 fit samples and writes the v2
registry as a direct mapping from `family|lang` to ordered
`[raw_score, probability]` points. A legacy flat list is treated as fit-only
data with no holdout.
`run_cascade` also accepts legacy v1 artifacts with `version: 1` and a `curves`
object. Raw scores must increase and calibrated probabilities must be
non-decreasing; values between points are linearly interpolated and scores
outside the range use the nearest endpoint. Override paths with
`make fit_calibration CALIBRATION_PAIRS=path/to/pairs.json CALIBRATION=path/to/calibration.json CALIBRATION_REPORT=path/to/report.json`
and `make run_cascade CALIBRATION=path/to/calibration.json`.

The pgvector backend requires applying [migrations/001_seed_vec.sql](./migrations/001_seed_vec.sql)
to a PostgreSQL database with pgvector installed. The default local backend is
the deterministic anchor embedder and in-memory index.

## Tests and lint

```shell
ruff check src tools
pytest -q
```
