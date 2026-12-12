import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "gen_media.py"


def test_writes_pngs_and_media_map(tmp_path):
    docs = tmp_path / "docs.jsonl"
    docs.write_text(
        "\n".join(
            json.dumps(
                {"id": f"d{i}", "lang": "en", "body": f"Body {i} sample text"}
            )
            for i in range(3)
        )
        + "\n",
        encoding="utf-8",
    )
    out = tmp_path / "media"
    media_map = tmp_path / "media_map.json"
    env = os.environ.copy()
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing if existing else ""
    )
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--documents",
            str(docs),
            "--out",
            str(out),
            "--map",
            str(media_map),
            "--n",
            "2",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert (out / "d0.png").exists()
    assert (out / "d1.png").exists()
    assert not (out / "d2.png").exists()
    payload = json.loads(media_map.read_text(encoding="utf-8"))
    assert set(payload) == {"d0", "d1"}
    assert payload["d0"][0]["kind"] == "image"
    assert Path(payload["d0"][0]["path"]) == out / "d0.png"
    assert "2 تصویر" in result.stdout
    assert "فونت=" in result.stdout
