"""Atomic Bronze → Silver → Gold build with source and reconciliation metadata."""

import json
import logging
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from mavih.operations import build_operations
from mavih.sources import (
    CONTRACT,
    DEMO_MARKER,
    KEYS,
    MANIFEST,
    OLIST_CONTRACT,
    checksum,
    filename,
    validate_header,
)

LOG = logging.getLogger(__name__)
RULES = {
    "orders": """customer_id IS NOT NULL AND order_purchase_timestamp IS NOT NULL
        AND order_status IN ('created','approved','invoiced','processing','shipped','delivered',
                             'unavailable','canceled')""",
    "customers": "customer_unique_id IS NOT NULL AND customer_state IS NOT NULL",
    "order_items": "product_id IS NOT NULL AND seller_id IS NOT NULL AND order_item_id > 0 "
    "AND price >= 0 AND freight_value >= 0",
    "order_payments": "payment_sequential > 0 AND payment_type IS NOT NULL AND payment_value >= 0",
    "order_reviews": "review_score BETWEEN 1 AND 5",
    "geolocation": "geolocation_zip_code_prefix BETWEEN 0 AND 99999 AND isfinite(geolocation_lat) "
    "AND isfinite(geolocation_lng) AND regexp_full_match(geolocation_state, '[A-Z]{2}')",
    "category_translation": "product_category_name_english IS NOT NULL",
}
GOLD_MAP = {
    "customers": None,
    "orders": "fact_orders",
    "order_items": "fact_order_items",
    "products": "dim_product",
    "sellers": "dim_seller",
    "order_payments": "fact_payments",
    "order_reviews": "fact_reviews",
}
COUNT = "SELECT count(*) FROM "


def stage(db, source, table, columns):
    path = source / filename(table)
    validate_header(path, columns)
    digest = checksum(path)
    db.execute(
        f"CREATE TABLE bronze.{table} AS SELECT * FROM read_csv(?, all_varchar=true, header=true)",
        [str(path)],
    )
    projected = ", ".join(
        f'try_cast(nullif(trim("{name}"), \'\') AS {kind}) AS "{name}"' for name, kind in columns.items()
    )
    db.execute(f"CREATE TEMP TABLE standardized AS SELECT {projected} FROM bronze.{table}")
    keys = KEYS.get(table, (next(iter(columns)),))
    valid_key = " AND ".join(f"{key} IS NOT NULL" for key in keys)
    where = f"WHERE {valid_key} AND ({RULES.get(table, 'true')})"
    # Deterministic canonical row, favor the latest answered review where there is a conflict.
    precedence = "review_answer_timestamp DESC NULLS LAST, " if table == "order_reviews" else ""
    order = precedence + ", ".join(f"{col} NULLS LAST" for col in columns)
    db.execute(f"""CREATE TABLE silver.{table} AS SELECT * FROM standardized {where}
        QUALIFY row_number() OVER (PARTITION BY {", ".join(keys)} ORDER BY {order}) = 1""")
    raw = db.execute(COUNT + f"bronze.{table}").fetchone()[0]
    valid = db.execute(COUNT + f"standardized {where}").fetchone()[0]
    silver = db.execute(COUNT + f"silver.{table}").fetchone()[0]
    raw_null = [f"""count(*) FILTER (WHERE nullif(trim("{name}"), '') IS NULL)""" for name in columns]
    raw_counts = db.execute(f"SELECT {', '.join(raw_null)} FROM bronze.{table}").fetchone()
    typed_counts = db.execute(
        "SELECT "
        + ", ".join(f'count(*) FILTER (WHERE "{name}" IS NULL)' for name in columns)
        + " FROM standardized"
    ).fetchone()
    audit = [
        (table, name, kind, before, after - before)
        for (name, kind), before, after in zip(columns.items(), raw_counts, typed_counts, strict=True)
    ]
    db.executemany("INSERT INTO meta.column_quality VALUES (?, ?, ?, ?, ?)", audit)
    missing_cells = sum(typed_counts)
    db.execute("DROP TABLE standardized")
    return table, raw, raw - valid, valid - silver, missing_cells, silver, digest


def validate(db):
    for table, columns in {
        "dim_customer": ("customer_key",),
        "dim_date": ("date_key",),
        "dim_product": ("product_id",),
        "dim_location": ("state",),
        "dim_category": ("category",),
        "dim_seller": ("seller_id",),
        "dim_payment_type": ("payment_type",),
        "fact_orders": ("order_id",),
        "fact_order_items": ("order_id", "item_id"),
        "fact_payments": ("order_id", "payment_sequential"),
        "fact_reviews": ("review_id", "order_id"),
    }.items():
        keys = ", ".join(columns)
        db.execute(f"ALTER TABLE gold.{table} ADD PRIMARY KEY ({keys})")
    condition = """SELECT (SELECT count(*) FROM gold.fact_orders) > 0
        AND (SELECT count(*) FROM gold.fact_order_items) > 0
        AND (SELECT sum(price) FROM gold.sales_items) = (SELECT sum(price) FROM gold.fact_order_items)
        AND (SELECT count(*) FROM gold.sales_items) = (SELECT count(*) FROM gold.fact_order_items)"""
    if not db.execute(condition).fetchone()[0]:
        raise ValueError("No valid orders/items or warehouse reconciliation failed")


def build(source, database, profile):
    source, database = Path(source), Path(database)
    if profile not in {"demo", "olist"}:
        raise ValueError("Unknown data profile")
    synthetic = (source / DEMO_MARKER).is_file()
    if synthetic != (profile == "demo"):
        raise ValueError("Source directory does not match the declared profile")
    contract = CONTRACT if synthetic else OLIST_CONTRACT
    manifest = None if synthetic else json.loads((source / MANIFEST).read_text(encoding="utf-8"))
    if manifest is not None and manifest["source"] != "olist":
        raise ValueError("Imported dataset lacks Olist source metadata")
    database.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=database.parent) as staging:
        temporary = Path(staging) / "build.duckdb"
        with duckdb.connect(str(temporary), config={"threads": 2}) as db:
            for schema in ("bronze", "silver", "gold", "simulation", "meta"):
                db.execute(f"CREATE SCHEMA {schema}")
            db.execute("""CREATE TABLE meta.column_quality (
                dataset VARCHAR, column_name VARCHAR, target_type VARCHAR, missing_values BIGINT,
                unparseable_values BIGINT)""")
            counts = [stage(db, source, table, columns) for table, columns in contract.items()]
            if manifest is not None:
                if manifest["files"] != {filename(row[0]): row[-1] for row in counts}:
                    raise ValueError("The CSV hashes do not match the imported manifest")
                db.execute("""CREATE TABLE meta.olist_source (
                    catalog VARCHAR, archive_name VARCHAR, archive_sha256 VARCHAR)""")
                archives = manifest["archives"] or [dict(name=None, sha256=None)]
                db.executemany(
                    "INSERT INTO meta.olist_source VALUES (?, ?, ?)",
                    [(manifest["catalog"], archive["name"], archive["sha256"]) for archive in archives],
                )
            else:
                db.execute("""CREATE TABLE silver.category_translation (
                    product_category_name VARCHAR, product_category_name_english VARCHAR)""")
            db.execute(Path(__file__).with_name("warehouse").joinpath("gold.sql").read_text())
            if manifest is not None:
                db.execute(Path(__file__).with_name("warehouse").joinpath("olist.sql").read_text())
            validate(db)
            build_operations(db)
            db.execute("""CREATE TABLE meta.quality (
                dataset VARCHAR, raw_rows INTEGER, invalid_rows INTEGER, duplicate_rows INTEGER,
                null_cells INTEGER, silver_rows INTEGER, sha256 VARCHAR, orphan_rows INTEGER)""")
            for row in counts:
                table, *_ = row
                gold = GOLD_MAP.get(table)
                orphan = row[-2] - db.execute(COUNT + f"gold.{gold}").fetchone()[0] if gold else 0
                db.execute("INSERT INTO meta.quality VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (*row, orphan))
                LOG.info(
                    "%s raw=%d invalid=%d duplicates=%d silver=%d orphans=%d",
                    table,
                    row[1],
                    row[2],
                    row[3],
                    row[-2],
                    orphan,
                )
            db.execute("CREATE TABLE meta.run (source VARCHAR, built_at TIMESTAMPTZ)")
            db.execute("INSERT INTO meta.run VALUES (?, ?)", [profile, datetime.now(UTC)])
        temporary.replace(database)
