import argparse
from pathlib import Path

from cogobs.coding import write_sheet
from cogobs.config import load as load_config
from cogobs.taxonomy.loader import load as load_taxonomy


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create a definition sheet with positive and sibling examples"
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=Path("config/dev.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    taxonomy = load_taxonomy()
    rows = write_sheet(taxonomy, taxonomy.families(), config["langs"], args.output)
    print(f"Wrote {rows} definition rows to {args.output}")


if __name__ == "__main__":
    main()
