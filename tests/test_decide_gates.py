import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "decide_gates.py"
OK = {
    "family": "V5",
    "lang": "fa",
    "alpha": 0.85,
    "ci_low": 0.78,
    "ci_high": 0.91,
    "state": "open",
}


def run(tmp_path, alpha, evaluation, config=None):
    reports = tmp_path / "reports"
    output = tmp_path / "data" / "gates.json"
    reports.mkdir()
    (reports / "alpha.json").write_text(
        json.dumps(alpha), encoding="utf-8"
    )
    (reports / "family_eval.json").write_text(
        json.dumps(evaluation), encoding="utf-8"
    )
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    command = [
        sys.executable,
        str(SCRIPT),
        "--alpha",
        str(reports / "alpha.json"),
        "--family-eval",
        str(reports / "family_eval.json"),
        "--output",
        str(output),
    ]
    if config is not None:
        command.extend(["--config", str(config)])
    subprocess.run(command, cwd=ROOT, env=env, check=True)
    return json.loads(output.read_text(encoding="utf-8"))


def test_scope_is_family(tmp_path):
    gates = run(
        tmp_path,
        {"V5|fa": OK},
        {"V5|fa": {"usable": True, "f1": 0.8, "support": 40}},
    )
    gate = gates["V5|fa"]

    assert gate["scope"] == "family"
    assert gate["vector"] is None


def test_low_support_is_unverified(tmp_path):
    gates = run(
        tmp_path,
        {"V5|fa": OK},
        {"V5|fa": {"usable": True, "f1": 0.9, "support": 5}},
    )

    assert gates["V5|fa"]["state"] == "unverified"


def test_unverified_alpha_stays_unverified(tmp_path):
    alpha = {"V5|fa": {**OK, "state": "unverified"}}
    evaluation = {"V5|fa": {"usable": True, "f1": 0.9, "support": 50}}

    assert run(tmp_path, alpha, evaluation)["V5|fa"]["state"] == "unverified"


def test_open_survives_sufficient_evidence(tmp_path):
    gates = run(
        tmp_path,
        {"V5|fa": OK},
        {"V5|fa": {"usable": True, "f1": 0.8, "support": 40}},
    )

    assert gates["V5|fa"]["state"] == "open"


def test_support_minimum_comes_from_config(tmp_path):
    config = tmp_path / "config.yaml"
    config.write_text(
        f'extends: "{(ROOT / "config" / "dev.yaml").as_posix()}"\n'
        "gates:\n  min_support: 50\n",
        encoding="utf-8",
    )
    gates = run(
        tmp_path,
        {"V5|fa": OK},
        {"V5|fa": {"usable": True, "f1": 0.9, "support": 40}},
        config=config,
    )

    assert gates["V5|fa"]["state"] == "unverified"
