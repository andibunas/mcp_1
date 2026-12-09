"""Entry point for the vector database project."""

from __future__ import annotations

import argparse
import logging
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Vector database project.")
    parser.add_argument(
        "--populate",
        nargs="?",
        const="full",
        choices=["full", "basic"],
        default=None,
        help="Populate a LanceDB table. 'full' (default when no value is given) writes the table "
             "'records' in data/. 'basic' writes the table 'docs' in lancedb_data/.",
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
    parser.add_argument(
        "--search",
        metavar="QUERY",
        default=None,
        help="Search the 'docs' table written by --populate=basic. Prints id, similarity and text.",
    )
    parser.add_argument(
        "--topic",
        default=None,
        help="With --search: only return rows with this topic.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="With --search: number of results (default: 2).",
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


def populate_basic() -> int:
    from vector_db.basic import DB_PATH, TABLE_NAME, BasicPopulator

    try:
        count = BasicPopulator().populate()
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Inserted {count} rows into '{TABLE_NAME}' at {DB_PATH}.")
    return 0


def search_basic(args: argparse.Namespace) -> int:
    from vector_db.basic import BasicPopulator

    try:
        hits = BasicPopulator().search(args.search, topic=args.topic, limit=args.limit or 2)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if not hits:
        print("No matches.")
    for h in hits:
        print(h["id"], h["similarity"], h["text"])
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.search is not None:
        if args.populate is not None or args.source or args.file or args.vectors or args.wipe:
            parser.error("--search cannot be combined with --populate or its options.")
        return search_basic(args)

    if args.topic is not None or args.limit is not None:
        parser.error("--topic and --limit require --search.")

    if args.populate is None:
        if args.source or args.file or args.vectors or args.wipe:
            parser.error("--source, --file, --vectors and --wipe require --populate.")
        print("Hello, world! Vector database project is up and running.")
        return 0

    if args.populate == "basic":
        if args.source or args.file or args.vectors or args.wipe:
            parser.error("--source, --file, --vectors and --wipe apply only to --populate (full).")
        return populate_basic()

    if args.file and args.source != "file":
        parser.error("--file requires --source file.")

    return populate(args)


if __name__ == "__main__":
    sys.exit(main())
