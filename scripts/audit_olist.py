"""Reproduce aggregate real-data findings and compare two independent warehouse builds."""

import argparse
import json
from datetime import date
from pathlib import Path

import duckdb

from mavih import analytics as a
from mavih.modeling import forecast, segmentation

ROOT = Path(__file__).resolve().parents[1]
SCOPE = a.Scope()


def audit(db):
    if db.execute("SELECT source FROM meta.run").fetchone() != ("olist",):
        raise ValueError("This audit requires an Olist warehouse")
    quality = a.rows(db, "SELECT * FROM meta.quality ORDER BY dataset")
    if len(quality) != 9:
        raise ValueError("Expected nine source files")
    for table in quality:
        assert table["raw_rows"] == table["invalid_rows"] + table["duplicate_rows"] + table["silver_rows"]
    executive = a.executive(db, SCOPE)
    reconciliation = a.rows(db, (ROOT / "sql" / "reconciliation.sql").read_text())
    commercial = reconciliation[0]
    for key, other in (
        ("revenue", "products"),
        ("freight", "freight"),
        ("payments", "paid"),
        ("orders", "orders"),
        ("items", "items"),
        ("customers", "customers"),
    ):
        assert executive[key] == commercial[other], key
    monthly = a.series(db, SCOPE)
    for metric in ("revenue", "orders", "items"):
        assert sum(month[metric] for month in monthly) == executive[metric], metric
    tables = [
        row[0]
        for row in db.execute("""SELECT table_name FROM information_schema.tables
              WHERE table_schema='gold' AND table_type='BASE TABLE' ORDER BY 1""").fetchall()
    ]
    fingerprints = {
        table: db.execute(f'SELECT count(*), bit_xor(hash(t)) FROM gold."{table}" t').fetchone()
        for table in tables
    }
    clients = segmentation(db, SCOPE)
    cluster_counts = {}
    for customer in clients["customers"]:
        cluster = customer.get("cluster")
        if cluster is not None:
            group = cluster_counts.setdefault(
                str(cluster), dict(customers=0, recency=0, frequency=0, monetary=0.0)
            )
            group["customers"] += 1
            for metric in ("recency", "frequency", "monetary"):
                group[metric] += float(customer[metric])
    for group in cluster_counts.values():
        for metric in ("recency", "frequency", "monetary"):
            group[metric] /= group["customers"]
    retention = [
        row
        for row in a.cohorts(db, SCOPE)
        if row["month_index"] == 1 and date(2017, 1, 1) <= row["cohort"] <= date(2018, 7, 1)
    ]
    # Conserve zero-return cohorts in the denominator even if the activity query has no row.
    cohort_population = db.execute("""SELECT count(*) FROM (
        SELECT min(purchase_date) AS first FROM gold.fact_orders WHERE commercial GROUP BY customer_key
    ) WHERE first >= DATE '2017-01-01' AND first < DATE '2018-08-01'""").fetchone()[0]
    timing = a.logistics(db, SCOPE)
    payment_mix = a.rows(
        db,
        """SELECT payment_type, count(*) AS records, sum(payment_value) AS paid
        FROM gold.fact_payments JOIN gold.fact_orders USING(order_id) WHERE commercial
        GROUP BY 1 ORDER BY paid DESC, payment_type""",
    )
    return dict(
        archives=a.rows(db, "SELECT * FROM meta.olist_source ORDER BY archive_name"),
        quality=quality,
        fingerprints=fingerprints,
        range=a.rows(
            db,
            """SELECT min(purchase_date) AS start,
            max(purchase_date) AS end FROM gold.fact_orders""",
        )[0],
        kpis=executive,
        financial_reconciliation=reconciliation,
        monthly=monthly,
        categories=a.categories(db, SCOPE),
        regions=a.regions(db, SCOPE),
        geo=a.rows(db, "SELECT * FROM meta.geo_coverage ORDER BY dataset"),
        status=a.rows(
            db, "SELECT status, count(*) AS orders FROM gold.fact_orders GROUP BY 1 ORDER BY 2 DESC"
        ),
        segmentation=clients["summary"],
        clustering=clients["clustering"],
        cluster_profiles=cluster_counts,
        basket=a.basket(db, SCOPE),
        retention_m1=dict(active=sum(row["active"] for row in retention), customers=cohort_population),
        logistics=timing,
        payment_mix=payment_mix,
        latency_reviews=a.rows(
            db,
            """SELECT delay_days>0 AS late, count(score) AS rated, avg(score) AS score
             FROM gold.order_service WHERE status='delivered' AND delay_days IS NOT NULL
             GROUP BY 1 ORDER BY 1""",
        ),
        forecast={
            target: {key: value for key, value in forecast(db, SCOPE, 4, target).items() if key != "history"}
            for target in ("units", "revenue")
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=ROOT / "data/processed/olist.duckdb")
    parser.add_argument(
        "--compare", type=Path, help="JSON from another build with the same software and files"
    )
    parser.add_argument("--output", type=Path, default=ROOT / "data/processed/olist-audit.json")
    args = parser.parse_args()
    with duckdb.connect(str(args.db), read_only=True, config={"threads": 2}) as db:
        evidence = json.loads(json.dumps(audit(db), default=str))
    if args.compare:
        other = json.loads(args.compare.read_text())
        for key in ("archives", "quality", "fingerprints", "kpis", "financial_reconciliation"):
            if evidence[key] != other[key]:
                raise ValueError(f"Independent builds differ in {key}")
        print(f"Reconciled {len(evidence['fingerprints'])} Gold tables across both builds")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n")
    print(args.output)


if __name__ == "__main__":
    main()
