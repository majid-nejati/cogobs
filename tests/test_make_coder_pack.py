import csv
import json

import pytest

from cogobs.coding import item_id
from cogobs.taxonomy.loader import Taxonomy
from tools.make_coder_pack import build_pack


@pytest.fixture
def taxonomy():
    return Taxonomy(
        {
            "V1": {
                "dims": {},
                "sub": {
                    "V1.1": {
                        "def": "First vector",
                        "fa": ["مثال"],
                        "ar": ["مثال"],
                        "en": ["example"],
                    },
                    "V1.2": {
                        "def": "Second vector",
                        "fa": ["نمونه"],
                        "ar": ["نموذج"],
                        "en": ["sample"],
                    },
                },
            }
        }
    )


def test_coder_pack_uses_source_ids_not_repeated_text_for_gold_mapping(
    taxonomy, tmp_path, capsys
):
    docs = [
        {
            "id": "doc-a",
            "lang": "en",
            "body": 'Repeated, "quoted" text',
            "vectors": ["V1.1"],
        },
        {
            "id": "doc-b",
            "lang": "en",
            "body": 'Repeated, "quoted" text',
            "vectors": ["V1.2"],
        },
        {
            "id": "doc-c",
            "lang": "en",
            "body": 'Repeated, "quoted" text',
            "vectors": ["V1.1"],
        },
    ]

    item_count, mapping_count, key_count, definition_count, counts = build_pack(
        docs,
        taxonomy,
        ["V1"],
        ["en"],
        tmp_path / "pack",
        seed=1,
        map_path=tmp_path / "data" / "pack_map.json",
    )

    with (tmp_path / "pack" / "items.csv").open(
        encoding="utf-8-sig", newline=""
    ) as source:
        items = list(csv.DictReader(source))
    with (tmp_path / "pack" / "calib_key.csv").open(
        encoding="utf-8-sig", newline=""
    ) as source:
        key = {row["item_id"]: row["vectors"] for row in csv.DictReader(source)}
    with (tmp_path / "pack" / "calib_sheet.csv").open(
        encoding="utf-8-sig", newline=""
    ) as source:
        calib_rows = list(csv.DictReader(source))
    with (tmp_path / "pack" / "main_sheet.csv").open(
        encoding="utf-8-sig", newline=""
    ) as source:
        main_rows = list(csv.DictReader(source))
    with (tmp_path / "pack" / "coders.csv").open(
        encoding="utf-8-sig", newline=""
    ) as source:
        coder_registry = list(csv.DictReader(source))
    instructions = (tmp_path / "pack" / "instructions.md").read_text(
        encoding="utf-8"
    )
    pack_map = json.loads(
        (tmp_path / "data" / "pack_map.json").read_text(encoding="utf-8")
    )
    coder_items = []
    coder_sheets = []
    for coder_index in range(1, 4):
        coder_dir = tmp_path / "pack" / "coders" / f"en_{coder_index}"
        with (coder_dir / "items.csv").open(
            encoding="utf-8-sig", newline=""
        ) as source:
            coder_items.append(list(csv.DictReader(source)))
        with (coder_dir / "main_sheet.csv").open(
            encoding="utf-8-sig", newline=""
        ) as source:
            coder_sheets.append(list(csv.DictReader(source)))

    expected = {
        item_id(document["id"], "V1"): document["vectors"][0]
        for document in docs
        if next(row for row in items if row["item_id"] == item_id(document["id"], "V1"))[
            "round"
        ]
        == "calib"
    }
    assert (item_count, mapping_count, key_count, definition_count) == (3, 3, 2, 2)
    assert counts == {"V1|en": 3}
    assert key == expected
    assert len(calib_rows) == 2
    assert len(main_rows) == 1
    assert coder_registry == [
        {"lang": "en", "slot": str(index), "coder_id": ""}
        for index in range(1, 4)
    ]
    assert capsys.readouterr().out.splitlines() == ["3 جایگاه کدگذار"]
    assert all(row["coder_id"] == "" for row in calib_rows + main_rows)
    assert all(row["text"] == docs[0]["body"] for row in items)
    assert all("vectors" not in row for row in items)
    assert pack_map == {
        item_id(document["id"], "V1"): {
            "doc_id": document["id"],
            "family": "V1",
            "vectors": document["vectors"],
        }
        for document in docs
    }
    assert "نسخهٔ ۱" in instructions
    assert "calib_sheet.csv" in instructions
    assert (tmp_path / "pack" / "returns").is_dir()
    assert all(
        [row["item_id"] for row in rows]
        == [row["item_id"] for row in items if row["lang"] == "en"]
        for rows in coder_items
    )
    assert [
        row["coder_id"] for row in coder_sheets[0]
    ] == ["en_1"]
    assert [
        row["coder_id"] for row in coder_sheets[1]
    ] == ["en_2"]
    assert [
        row["coder_id"] for row in coder_sheets[2]
    ] == ["en_3"]

    with pytest.raises(FileExistsError, match="Refusing to overwrite"):
        build_pack(
            docs,
            taxonomy,
            ["V1"],
            ["en"],
            tmp_path / "pack",
            seed=1,
            map_path=tmp_path / "data" / "pack_map.json",
        )
