"""Entry point for the vector database project."""

from __future__ import annotations

import argparse
import logging
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Vector database project.")
    parser.add_argument(
        "--populate",
        action="store_true",
        help="Populate the LanceDB table in data/.",
    )
    parser.add_argument(
        "--source",
        choices=["sample", "file"],
        default=None,
        help="Where records come from: built-in sample data or a JSON file (default: sample).",
    )
    parser.add_argument(
        "--file",
        default=None,
        help="JSON records file, used with --source file. Relative paths are from the project folder (default: data/records.json).",
    )
    parser.add_argument(
        "--vectors",
        choices=["random", "model", "file"],
        default=None,
        help="Where vectors come from: random, an embedding model, or the JSON file (default: random).",
    )
    parser.add_argument(
        "--wipe",
        action="store_true",
        help="Drop the existing table before inserting.",
    )
    return parser


def populate(args: argparse.Namespace) -> int:
    from vector_db.populator import LanceDBPopulator

    source = args.source or "sample"
    vectors = args.vectors or "random"
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    try:
        populator = LanceDBPopulator()
        inserted, total = populator.populate(
            source=source,
            vectors=vectors,
            records_file=args.file,
            wipe=args.wipe,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(
        f"Inserted {inserted} rows into '{populator.table_name}' "
        f"at {populator.db_path} (table now has {total} rows)."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.populate:
        if args.source or args.file or args.vectors or args.wipe:
            parser.error("--source, --file, --vectors and --wipe require --populate.")
        print("Hello, world! Vector database project is up and running.")
        return 0

    if args.file and args.source != "file":
        parser.error("--file requires --source file.")

    return populate(args)


if __name__ == "__main__":
    sys.exit(main())
