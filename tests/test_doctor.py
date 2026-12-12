import json

from tools import doctor


def test_missing_products_index_fails(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(doctor, "INDEX", tmp_path / "reports" / "products_index.json")
    monkeypatch.setattr(doctor, "bootstrap", lambda: None)

    assert doctor.main() == 1
    report = json.loads((tmp_path / "reports" / "doctor.json").read_text(encoding="utf-8"))
    by_name = {item["name"]: item for item in report["checks"]}
    assert by_name["L1 حالت متن"]["ok"] is True
    assert by_name["محصول L5"] == {
        "name": "محصول L5",
        "ok": False,
        "detail": "گزارش نیست",
    }


def test_published_index_passes_language_coverage(tmp_path, monkeypatch):
    index = [
        {"lang": "fa", "status": "published", "claims": 1, "stopped_at": None},
        {"lang": "ar", "status": "blocked", "claims": 0, "stopped_at": "x"},
        {"lang": "en", "status": "partial", "claims": 1, "stopped_at": "y"},
    ]
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "products_index.json").write_text(json.dumps(index), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(doctor, "INDEX", reports / "products_index.json")
    monkeypatch.setattr(doctor, "bootstrap", lambda: None)
    monkeypatch.setattr(doctor, "load_cfg", lambda _path: {"langs": ["fa", "ar", "en"]})

    assert doctor.main() == 0
    report = json.loads((reports / "doctor.json").read_text(encoding="utf-8"))
    names = {item["name"]: item["ok"] for item in report["checks"]}
    assert names["L1 حالت متن"] is True
    assert names["محصول منتشرشده"] is True
    assert names["هم‌پوشانی زبان محصول"] is True


def test_l1_media_on_fails_text_mode_check(tmp_path, monkeypatch):
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "l1_ready.json").write_text(
        json.dumps({"media_on": True, "units": 1}),
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(doctor, "INDEX", reports / "products_index.json")
    monkeypatch.setattr(doctor, "L1_READY", reports / "l1_ready.json")
    monkeypatch.setattr(doctor, "bootstrap", lambda: None)

    assert doctor.main() == 1
    report = json.loads((reports / "doctor.json").read_text(encoding="utf-8"))
    by_name = {item["name"]: item for item in report["checks"]}
    assert by_name["L1 حالت متن"]["ok"] is False
    assert "media_on=True" in by_name["L1 حالت متن"]["detail"]


def test_no_published_product_fails(tmp_path, monkeypatch):
    index = [
        {"lang": "fa", "status": "blocked", "claims": 0, "stopped_at": "x"},
        {"lang": "ar", "status": "blocked", "claims": 0, "stopped_at": "x"},
        {"lang": "en", "status": "blocked", "claims": 0, "stopped_at": "x"},
    ]
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "products_index.json").write_text(json.dumps(index), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(doctor, "INDEX", reports / "products_index.json")
    monkeypatch.setattr(doctor, "bootstrap", lambda: None)
    monkeypatch.setattr(doctor, "load_cfg", lambda _path: {"langs": ["fa", "ar", "en"]})

    assert doctor.main() == 1
