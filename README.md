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

The Python package also provides confidence-band decisions and decision costs
(`cogobs.calib`), LLM token-budget accounting (`cogobs.l2`), binary/selective
metrics and nominal inter-rater alpha (`cogobs.eval`), and language coverage
auditing (`cogobs.xling`). These are small, deterministic primitives; no model
service or production evaluation pipeline is included.

The demo taxonomy and generated files are fixtures, not validated clinical or
psychological instruments. The commands intentionally do not claim evaluation
results without data and a defined method.

## Tests and lint

```shell
ruff check src tools
pytest -q
```
