import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def w(path, data):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data), encoding="utf-8")


def run():
    env = os.environ.copy()
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(ROOT / "src") + (
        os.pathsep + existing if existing else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, "tools/ops_brief.py"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def base(backend_real=True, coders=3, gates=5, complete=0, published=0):
    reports = ROOT / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    for stale in reports.glob("product_*.json"):
        stale.unlink()
    w("reports/run_summary.json", {"backend_real": backend_real})
    w("reports/backend_doctor.json", {"p95_ms": 200})
    w(
        "data/gates.json",
        {
            f"V{i}|fa": {"state": "open" if i < gates else "closed"}
            for i in range(5)
        },
    )
    w("reports/e_chain.json", {"complete_e2": complete, "by_next": {}})
    if published:
        w("reports/product_map_fa.json", {"status": "published"})
    if coders:
        (ROOT / "pack").mkdir(exist_ok=True)
        (ROOT / "pack" / "coders.csv").write_text(
            "lang,slot,coder_id\n"
            + "".join(f"fa,{i},k{i}\n" for i in range(1, coders + 1)),
            encoding="utf-8",
        )


def test_backend_first():
    base(backend_real=False)
    result = run()
    assert result.returncode == 1 and "backend" in result.stdout


def test_coders_second():
    base(coders=1)
    assert "coders" in run().stdout


def test_gates_third():
    base(gates=0)
    assert "gates" in run().stdout


def test_exposure_fourth():
    base()
    assert "exposure" in run().stdout


def test_publish_when_evidence():
    base(complete=3)
    assert "publish" in run().stdout


def test_brief_markdown_written():
    base()
    run()
    assert "فرضیهٔ تحلیلی" in (
        ROOT / "reports" / "brief.md"
    ).read_text(encoding="utf-8")


def test_not_built_products_listed():
    base()
    run()
    assert "not_built" in (
        ROOT / "reports" / "brief.json"
    ).read_text(encoding="utf-8")
