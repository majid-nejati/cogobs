from cogobs.taxonomy.loader import load


def main() -> None:
    taxonomy = load()
    print(
        f"Validated {len(taxonomy)} vectors across "
        f"{len(taxonomy.families())} families."
    )


if __name__ == "__main__":
    main()
