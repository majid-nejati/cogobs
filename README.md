# CogObs

CogObs is a calibration-first cognitive observatory scaffold. The current
repository contains multilingual text normalization and a small demonstration
taxonomy; it does not include a validated evaluation dataset or a model.

## Setup

```shell
python -m pip install -e ".[dev]"
```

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
`make threshold_sweep`.

The commands that evaluate real data require corresponding user-provided files:
`data/documents.jsonl`, `data/seed_corpus.jsonl`, timestamped L3 documents,
alpha-unit JSONL, or a score CSV. These inputs are not included here. The
repository still has only a one-vector demonstration taxonomy and no validated
evaluation corpus or human annotations; therefore it cannot produce validated
gates or meaningful production results. Missing calibration data leaves
predictions unaccepted rather than treating an unverified gate as open.

The pipeline JSONL schemas are explicit: source documents use `id`, `lang`,
and `text` (optionally `timestamp`); seed rows use `lang`, `text`, and
`vector_id`; L3 records use `id`, timezone-aware `timestamp`, and a `vectors`
list; alpha rows use a `labels` list. Gate entries need `vector`, `lang`,
`alpha`, `u_p_given_v`, and `ci.low` (`ci.high` is optional). A gate is open only
when both configured agreement thresholds are met and its lower confidence
bound clears the alpha threshold.

The pgvector backend requires applying [migrations/001_seed_vec.sql](./migrations/001_seed_vec.sql)
to a PostgreSQL database with pgvector installed. The default local backend is
the deterministic anchor embedder and in-memory index.

## Tests and lint

```shell
ruff check src tools
pytest -q
```
