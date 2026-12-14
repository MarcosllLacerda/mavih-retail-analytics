"""Build source profiles and export Power BI data in the project directory."""

import argparse
import logging
import os
from pathlib import Path

import duckdb

from mavih.modeling import forecast
from mavih.analytics import Scope
from mavih.pipeline import build
from mavih.sources import generate_demo, import_archive

DEMO_DATABASE = Path("data/processed/mavih.duckdb")
OLIST_DATABASE = Path("data/processed/olist.duckdb")
DEFAULT_DATABASE = (
    Path(os.environ["MAVIH_DB"])
    if "MAVIH_DB" in os.environ
    else (OLIST_DATABASE if OLIST_DATABASE.is_file() else DEMO_DATABASE)
)


def export_bi(db, output):
    output.mkdir(parents=True, exist_ok=True)
    profile = db.execute("SELECT source FROM meta.run").fetchone()[0]
    if profile not in {"olist", "demo"}:
        raise ValueError("Unsupported warehouse profile")
    tables = db.execute("""SELECT table_schema, table_name FROM information_schema.tables
        WHERE table_schema IN ('gold','simulation','meta') AND table_type='BASE TABLE'
        ORDER BY 1,2""").fetchall()
    for schema, table in tables:
        source = "simulation" if schema == "simulation" else profile
        db.execute(
            f"COPY (SELECT *, '{source}' AS data_source FROM {schema}.{table}) TO ? (FORMAT CSV, HEADER true)",
            [str(output / f"{schema}_{table}.csv")],
        )


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=os.getenv("MAVIH_DB"))
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo")
    demo.add_argument("--input", type=Path, default=Path("data/synthetic/demo"))
    ingest = commands.add_parser("import-olist")
    ingest.add_argument("archives", nargs="+", type=Path)
    ingest.add_argument("--output", type=Path, default=Path("data/raw/olist"))
    pipeline = commands.add_parser("build")
    pipeline.add_argument("--input", type=Path, default=Path("data/raw/olist"))
    export = commands.add_parser("export-bi")
    export.add_argument("--output", type=Path, default=Path("data/processed/power-bi"))
    evaluate = commands.add_parser("forecast")
    evaluate.add_argument("--horizon", type=int, choices=range(1, 13), default=4)
    evaluate.add_argument("--target", choices=["units", "revenue"], default="units")
    args = parser.parse_args()
    if args.command == "demo":
        generate_demo(args.input)
        build(args.input, args.db or DEMO_DATABASE, "demo")
    elif args.command == "import-olist":
        archive, *parts = args.archives
        manifest = import_archive(archive, args.output, *parts)
        logging.info("Imported %d CSVs from %d ZIPs", len(manifest["files"]), len(manifest["archives"]))
    elif args.command == "build":
        build(args.input, args.db or OLIST_DATABASE, "olist")
    else:
        with duckdb.connect(str(args.db or DEFAULT_DATABASE), read_only=True) as db:
            if args.command == "export-bi":
                export_bi(db, args.output)
            else:
                import json

                print(json.dumps(forecast(db, Scope(), args.horizon, args.target), default=str, indent=2))


if __name__ == "__main__":
    main()
