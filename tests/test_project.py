import csv
import os
from datetime import date
from pathlib import Path
from zipfile import ZipFile

import duckdb
import numpy as np
import pytest
from fastapi.testclient import TestClient

from mavih.analytics import Scope, basket, cohorts, executive, options, series
from mavih.api import create_app
from mavih.cli import export_bi
from mavih.modeling import evaluate_forecast, forecast, measure_errors, segmentation
from mavih.operations import financial, inventory
from mavih.pipeline import build
from mavih.sources import CONTRACT, OLIST_CONTRACT, filename, generate_demo, import_archive, write_csv


@pytest.fixture(scope="module")
def source(tmp_path_factory):
    folder = tmp_path_factory.mktemp("demo")
    generate_demo(folder, weeks=32)
    return folder


@pytest.fixture(scope="module")
def database(tmp_path_factory, source):
    destination = tmp_path_factory.mktemp("warehouse") / "demo.duckdb"
    build(source, destination, "demo")
    return destination


@pytest.fixture
def db(database):
    with duckdb.connect(str(database), read_only=True, config={"threads": 2}) as connection:
        yield connection


@pytest.fixture
def client(database):
    with TestClient(create_app(database, static=Path("/missing"))) as test_client:
        yield test_client


def test_ingestion_archive(source, tmp_path):
    archive = tmp_path / "source.zip"
    other = tmp_path / "part_2.zip"
    with ZipFile(archive, "w") as first, ZipFile(other, "w") as second:
        for table, columns in OLIST_CONTRACT.items():
            path = source / filename(table)
            records = []
            if table in CONTRACT:
                with path.open(newline="") as stream:
                    records = list(csv.DictReader(stream))
            write_csv(tmp_path / path.name, columns, ([row.get(c) for c in columns] for row in records))
            bundle = first if table in CONTRACT else second
            bundle.write(tmp_path / path.name, arcname=path.name)
        first.writestr("../ignored.txt", "ignored")
    destination = tmp_path / "bronze"
    with pytest.raises(ValueError, match="Missing CSVs"):
        import_archive(archive, destination)
    assert not destination.exists()
    manifest = import_archive(archive, destination, other)
    assert len(manifest["archives"]) == 2 and len(manifest["files"]) == 9
    assert (destination / filename("orders")).read_bytes() == (source / filename("orders")).read_bytes()
    assert not (tmp_path / "ignored.txt").exists()
    with pytest.raises(ValueError, match="Duplicate ZIP member"):
        import_archive(archive, destination, other, other)


def test_quality_duplicate_invalid_orphan_and_atomic_rebuild(tmp_path):
    source = tmp_path / "raw"
    generate_demo(source, weeks=1)
    path = source / filename("order_items")
    with path.open(newline="") as stream:
        _, first, *_ = csv.reader(stream)
    with path.open("a", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(first)
        writer.writerow([first[0], "0", *first[2:]])
        writer.writerow(["UNKNOWN_ORDER", *first[1:]])
    database = tmp_path / "warehouse.duckdb"
    counts = []
    for _ in range(2):
        build(source, database, "demo")
        with duckdb.connect(str(database), read_only=True) as connection:
            assert connection.execute("""SELECT invalid_rows, duplicate_rows, orphan_rows
                FROM meta.quality WHERE dataset='order_items'""").fetchone() == (1, 1, 1)
            counts.append(
                connection.execute("SELECT count(*), sum(price) FROM gold.fact_order_items").fetchone()
            )
    assert counts[0] == counts[1]
    path.write_text("invalid\nheader\n")
    with pytest.raises(ValueError, match="Invalid header"):
        build(source, database, "demo")
    with duckdb.connect(str(database), read_only=True) as connection:
        assert (
            connection.execute("SELECT count(*), sum(price) FROM gold.fact_order_items").fetchone()
            == counts[0]
        )


def test_star_and_metrics_reconcile_without_fanout(db):
    metrics = executive(db, Scope())
    check = db.execute("""SELECT sum(price), sum(freight), count(*)
        FROM gold.fact_order_items WHERE order_id IN (SELECT order_id FROM gold.fact_orders WHERE commercial)
        """).fetchone()
    assert (metrics["revenue"], metrics["freight"], metrics["items"]) == check
    assert metrics["ticket"] == pytest.approx(float(check[0]) / metrics["orders"])
    assert metrics["payments"] != metrics["revenue"]
    assert metrics["orders"] >= metrics["customers"] > metrics["recurring"] > 0
    assert db.execute("SELECT count(*) = count(DISTINCT customer_key) FROM gold.dim_customer").fetchone()[0]


def test_segmentation_and_association(db):
    result = segmentation(db, Scope())
    assert sum(group["customers"] for group in result["summary"]) == len(result["customers"])
    assert all(
        1 <= key <= 5
        for customer in result["customers"]
        for key in (customer["r"], customer["f"], customer["m"])
    )
    assert result["clustering"]["k"] in (2, 3, 4)
    rules = basket(db, Scope(), support=0.005)
    assert 0 < rules["multicategory"] < rules["transactions"]
    assert all(rule["together"] >= 5 and rule["support"] >= 0.005 for rule in rules["rules"])


def test_forecast_chronology_and_empty_scope(db):
    result = forecast(db, Scope(), 4)
    assert len(result["projections"]) == 4
    assert result["projections"][0]["week"] > result["history"][-1]["week"]
    assert min(result["metrics"], key=lambda model: model["mae"])["model"] == result["model"]
    assert all(row["units"] >= 0 for row in result["projections"])
    assert "revenue" in forecast(db, Scope(), 4, "revenue")["projections"][0]
    assert forecast(db, Scope(start=date(2033, 1, 1)))["model"] is None


def test_simulations(db):
    values = financial(100, 30, 10, 100, 10, 10)
    assert values["revenue"] == 900
    assert values["gross_profit"] == 600
    assert values["contribution"] == 500
    assert values["break_even"] == 2
    assert financial(100, 100, 1, 100, 0, 100)["break_even"] is None
    stocks = inventory(db)
    assert len(stocks) == 6 and all(row["reorder_point"] >= row["safety_stock"] for row in stocks)
    assert (
        db.execute("""SELECT count(*) FROM simulation.fact_inventory
        WHERE opening_stock + received - units_sold <> closing_stock""").fetchone()[0]
        == 0
    )


def test_api_filter_pagination_and_export(client, db):
    all_products = client.get("/api/products?size=2").json()
    next_products = client.get("/api/products?size=2&page=2").json()
    assert all_products["has_next"] and all_products["rows"] != next_products["rows"]
    opts = options(db)
    category, state = opts["categories"][0]["value"], opts["states"][0]
    params = dict(category=category, state=state, start=opts["start"], end=opts["end"])
    filtered = client.get("/api/executive", params=params)
    assert filtered.status_code == 200
    assert all(row["state"] == state for row in filtered.json()["regions"])
    assert 0 < float(filtered.json()["kpis"]["revenue"]) < float(executive(db, Scope())["revenue"])
    output = client.get("/api/export/products", params=params)
    records = list(csv.DictReader(output.text.splitlines()))
    assert client.get("/openapi.json").status_code == 200
    assert output.status_code == 200 and output.headers["content-disposition"].endswith('"products.csv"')
    assert records and all(row["category"] == category and row["source"] == "demo" for row in records)
    assert client.get("/api/products?size=1000").status_code == 422
    assert client.get("/api/products?start=2025-01-02&end=2025-01-01").status_code == 422
    assert client.get("/api/products?category=unknown").json()["rows"] == []
    assert client.get("/api/export/invalid").status_code == 404


def test_api_domain_contracts(client, tmp_path):
    for domain in (
        "health",
        "executive",
        "series",
        "products",
        "customers",
        "segmentation",
        "cohorts",
        "forecast",
        "logistics",
        "quality",
        "basket",
        "inventory",
        "finance/products",
        "finance/categories",
    ):
        assert client.get(f"/api/{domain}").status_code == 200, domain
    values = dict(price=100, unit_cost=30, variable_expense=10, fixed_cost=100, volume=10, discount=10)
    assert client.post("/api/finance", json=values).json()["revenue"] == 900
    assert client.post("/api/finance", json={**values, "discount": 101}).status_code == 422
    with TestClient(create_app(tmp_path / "missing.duckdb")) as missing:
        assert missing.get("/api/health").status_code == 503


def test_bi_export(db, tmp_path):
    export_bi(db, tmp_path)
    assert (tmp_path / "gold_fact_orders.csv").read_text().startswith("order_id,customer_key,state,")
    for file, source in (("simulation_fact_inventory.csv", "simulation"), ("gold_fact_orders.csv", "demo")):
        with (tmp_path / file).open() as stream:
            assert next(csv.DictReader(stream))["data_source"] == source


def test_holdout_cannot_change_model_selection():
    history = np.array([100 + i * 2 + (i % 5) ** 2 for i in range(87)], dtype=float)
    baseline = evaluate_forecast(history, 4)
    shifted = history.copy()
    shifted[-4:] *= 100
    changed = evaluate_forecast(shifted, 4)
    assert baseline[:2] == changed[:2]
    assert baseline[2] != changed[2]
    np.testing.assert_array_equal(baseline[3], changed[3])
    assert measure_errors(np.zeros(4), np.zeros(4)) == dict(mae=0.0, rmse=0.0, wape=None)


def test_basket_category_does_not_shrink_transaction_population(db):
    full = basket(db, Scope(), support=0.001, confidence=0.005)
    category = full["rules"][0]["antecedent"]
    filtered = basket(db, Scope(category=category), support=0.001, confidence=0.005)
    assert filtered["transactions"] == full["transactions"]
    assert filtered["multi_item"] == full["multi_item"]
    assert filtered["rules"] and all(
        category in (rule["antecedent"], rule["consequent"]) for rule in filtered["rules"]
    )


def test_financial_fixture_and_cohorts():
    with duckdb.connect() as db:
        db.execute("""
        CREATE SCHEMA gold;
        CREATE TABLE gold.fact_orders AS SELECT * FROM (VALUES
            ('A', 'u', DATE '2024-01-04', 'SP', true, 'delivered'),
            ('B', 'u', DATE '2024-02-06', 'SP', true, 'delivered'),
            ('C', 'v', DATE '2024-02-07', 'RJ', false, 'canceled'),
            ('D', 'w', DATE '2024-02-08', 'SP', true, 'delivered')
        ) t(order_id, customer_key, purchase_date, state, commercial, status);
        CREATE TABLE gold.sales_items AS SELECT * FROM (VALUES
            ('A', 'x', 50, 10), ('A', 'y', 30, 5), ('B', 'x', 20, 4), ('C', 'x', 200, 20)
        ) i(order_id, category, price, freight) JOIN gold.fact_orders USING(order_id);
        CREATE TABLE gold.fact_payments AS SELECT * FROM (VALUES
            ('A', 60), ('A', 34), ('B', 24), ('C', 220)
        ) p(order_id, payment_value);
        CREATE VIEW gold.order_service AS SELECT *, NULL::DOUBLE AS score, NULL::INT AS delay_days
        FROM gold.fact_orders;
        CREATE TABLE gold.dim_date AS SELECT day::DATE AS date_key
        FROM generate_series(DATE '2024-01-01', DATE '2024-02-29', INTERVAL '1 day') AS t(day);
        """)
        whole = executive(db, Scope())
        assert (whole["revenue"], whole["freight"], whole["payments"]) == (100, 19, 118)
        assert (whole["orders"], whole["customers"], whole["recurring"], whole["canceled"]) == (3, 2, 1, 1)
        assert whole["ticket"] == pytest.approx(100 / 3)
        filtered = executive(db, Scope(category="x"))
        assert (filtered["revenue"], filtered["freight"], filtered["payments"], filtered["orders"]) == (
            70,
            14,
            118,
            2,
        )
        assert sum(row["orders"] for row in series(db, Scope())) == 3
        assert executive(db, Scope(state="AM"))["ticket"] is None
        assert cohorts(db, Scope(start=date(2024, 2, 1)))[0]["month_index"] == 1


@pytest.mark.skipif(not os.getenv("MAVIH_REAL_TEST_DB"), reason="requires supplied Olist data")
def test_imported_olist_reconciles():
    with duckdb.connect(os.environ["MAVIH_REAL_TEST_DB"], read_only=True) as db:
        assert db.execute("SELECT source FROM meta.run").fetchone() == ("olist",)
        assert db.execute("SELECT count(*) FROM meta.quality").fetchone() == (9,)
        assert db.execute("SELECT coalesce(sum(orphan_rows), 0) FROM meta.quality").fetchone() == (0,)
        metrics = executive(db, Scope())
        reference = db.execute(Path("sql/reconciliation.sql").read_text()).fetchone()
        assert (metrics["orders"], metrics["customers"], metrics["items"]) == reference[1:4]
        assert (metrics["revenue"], metrics["freight"], metrics["payments"]) == reference[5:8]
        assert metrics["revenue"] > 0 and metrics["customers"] <= metrics["orders"]
        result = forecast(db, Scope())
        assert result["holdout_start"] < result["holdout_end"] < result["projections"][0]["week"]
