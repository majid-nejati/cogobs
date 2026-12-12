import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "exposure_template.py"


def test_writes_zero_reach_rows(tmp_path):
    traps = tmp_path / "traps.jsonl"
    out = tmp_path / "exposure.json"
    traps.write_text(
        "\n".join(
            json.dumps({"operation_id": op_id}) for op_id in ("o1", "o2")
        )
        + "\n",
        encoding="utf-8",
    )
    env = os.environ.copy()
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing if existing else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--traps",
            str(traps),
            "--out",
            str(out),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload == {
        "o1": {"reach": 0, "source": "", "method": ""},
        "o2": {"reach": 0, "source": "", "method": ""},
    }
    assert "2 عملیات" in result.stdout
