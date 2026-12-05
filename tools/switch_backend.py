"""سوئیچ بک‌اند با چک سلامت و ثبت اثر انگشت."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

from cogobs.config import load as load_cfg
from cogobs.l2.backends import BackendUnavailable, check
from cogobs.l2.fingerprint import write

MODES = {
    "mock": {"embedder": "anchor", "llm": "mock"},
    "real": {"embedder": "http", "llm": "http"},
}


def _updated_config_text(text: str, mode: str) -> str:
    for key, value in MODES[mode].items():
        pattern = re.compile(rf"(^  {re.escape(key)}: ).*$", flags=re.MULTILINE)
        text, count = pattern.subn(
            lambda match, value=value: f"{match.group(1)}{value}", text
        )
        if count != 1:
            raise ValueError(f"Expected one backend.{key} entry in config/base.yaml")
    parsed = yaml.safe_load(text)
    if not isinstance(parsed, dict) or not isinstance(parsed.get("backend"), dict):
        raise TypeError("config/base.yaml must contain a backend mapping")
    if any(parsed["backend"].get(key) != value for key, value in MODES[mode].items()):
        raise ValueError("Failed to update backend mode in config/base.yaml")
    return text


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1 or argv[0] not in MODES:
        print("استفاده: switch_backend.py mock|real", file=sys.stderr)
        return 2
    mode = argv[0]

    config = load_cfg("config/dev.yaml")
    backend = config["backend"]
    backend.update(MODES[mode])
    try:
        check(config)
    except BackendUnavailable as error:
        print(f"هشدار: {error}", file=sys.stderr)
        if mode == "real":
            return 1

    path = Path("config/base.yaml")
    updated_text = _updated_config_text(path.read_text(encoding="utf-8"), mode)
    path.write_text(updated_text, encoding="utf-8")

    embed_model = backend.get("embed_model_id") or backend["embed_url"]
    llm_model = backend.get("llm_model_id") or backend["llm_url"]
    fingerprint = write(config, embed_model, llm_model)
    print(f"حالت {mode} | اثر انگشت {fingerprint}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
