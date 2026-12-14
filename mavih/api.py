"""FastAPI read-only analytics API and bundled dashboard."""

import csv
import io
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

import duckdb
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from mavih import analytics as a
from mavih.cli import DEFAULT_DATABASE
from mavih.modeling import forecast, segmentation
from mavih.operations import financial, inventory

MAX_EXPORT = 100_000


class Scenario(BaseModel):
    price: float = Field(ge=0, le=1e6, allow_inf_nan=False)
    unit_cost: float = Field(ge=0, le=1e6, allow_inf_nan=False)
    variable_expense: float = Field(ge=0, le=1e6, allow_inf_nan=False)
    fixed_cost: float = Field(ge=0, le=1e9, allow_inf_nan=False)
    volume: int = Field(ge=0, le=1_000_000)
    discount: float = Field(ge=0, le=100, allow_inf_nan=False)


def create_app(database: Path = DEFAULT_DATABASE, static=Path("frontend/dist")):
    app = FastAPI(title="Mavih Retail Analytics", version="0.1.0")

    def connect() -> Iterator[duckdb.DuckDBPyConnection]:
        if not database.is_file():
            raise HTTPException(503, "Warehouse indisponível. Execute o pipeline.")
        with duckdb.connect(str(database), read_only=True, config={"threads": 2}) as db:
            yield db

    DB = Annotated[duckdb.DuckDBPyConnection, Depends(connect)]

    def filters(
        start: date | None = None,
        end: date | None = None,
        state: Annotated[str | None, Query(pattern=r"^[A-Z]{2}$")] = None,
        category: Annotated[str | None, Query(min_length=1, max_length=80)] = None,
    ):
        if start and end and start > end:
            raise HTTPException(422, "A data inicial deve anteceder ou coincidir com a data final.")
        return a.Scope(start=start, end=end, state=state, category=category)

    Scope = Annotated[a.Scope, Depends(filters)]
    Page = Annotated[int, Query(ge=1, le=100000)]
    Size = Annotated[int, Query(ge=1, le=100)]

    @app.get("/api/health")
    def health(db: DB):
        return {"status": "ok", "source": db.execute("SELECT source FROM meta.run").fetchone()[0]}

    @app.get("/api/options")
    def options(db: DB):
        return a.options(db)

    @app.get("/api/executive")
    def executive(db: DB, scope: Scope):
        return dict(
            kpis=a.executive(db, scope),
            series=a.series(db, scope),
            categories=a.categories(db, scope),
            regions=a.regions(db, scope),
        )

    @app.get("/api/series")
    def series(db: DB, scope: Scope):
        return a.series(db, scope)

    @app.get("/api/products")
    def products(db: DB, scope: Scope, page: Page = 1, size: Size = 20):
        return a.paged(db, a.PRODUCTS, scope, [], (page, size))

    @app.get("/api/customers")
    def customers(db: DB, scope: Scope, page: Page = 1, size: Size = 20):
        return a.customer_rows(db, scope, (page, size))

    @app.get("/api/segmentation")
    def segments(db: DB, scope: Scope, page: Page = 1, size: Size = 20):
        result = segmentation(db, scope)
        start = (page - 1) * size
        customers = result.pop("customers")
        return {
            **result,
            "rows": customers[start : start + size],
            "page": page,
            "has_next": start + size < len(customers),
        }

    @app.get("/api/cohorts")
    def cohorts(db: DB, scope: Scope):
        return a.cohorts(db, scope)

    @app.get("/api/basket")
    def basket(
        db: DB,
        scope: Scope,
        support: Annotated[float, Query(gt=0, le=1)] = 0.01,
        confidence: Annotated[float, Query(gt=0, le=1)] = 0.1,
    ):
        return a.basket(db, scope, support, confidence)

    @app.get("/api/forecast")
    def demand(
        db: DB,
        scope: Scope,
        horizon: Annotated[int, Query(ge=1, le=12)] = 4,
        target: Literal["units", "revenue"] = "units",
    ):
        return forecast(db, scope, horizon, target)

    @app.get("/api/logistics")
    def logistics(db: DB, scope: Scope):
        return a.logistics(db, scope)

    @app.get("/api/quality")
    def quality(db: DB):
        return a.rows(db, "SELECT * FROM meta.quality ORDER BY dataset")

    @app.get("/api/inventory")
    def stock(db: DB):
        return {"source": "simulation", "rows": inventory(db)}

    @app.get("/api/finance/products")
    def finance_catalog(db: DB):
        return a.rows(db, "SELECT * FROM simulation.product_performance ORDER BY sku")

    @app.get("/api/finance/categories")
    def finance_categories(db: DB):
        return a.rows(
            db,
            """SELECT category, sum(volume) AS units, round(sum(revenue), 2) AS revenue,
            round(sum(gross_profit), 2) AS gross_profit, round(sum(contribution), 2) AS contribution,
            round(sum(operating_result), 2) AS operating_result
            FROM simulation.product_performance GROUP BY 1 ORDER BY contribution DESC, 1""",
        )

    @app.post("/api/finance")
    def finance(scenario: Scenario):
        return {"source": "simulation", **financial(**scenario.model_dump())}

    @app.get("/api/export/{domain}")
    def export(domain: str, db: DB, scope: Scope):
        sqls = {
            "products": (a.PRODUCTS, []),
            "customers": (a.CUSTOMERS, [scope.end]),
            "series": (
                "SELECT purchase_date, sum(price) AS revenue, count(*) AS items "
                "FROM sales GROUP BY 1 ORDER BY 1",
                [],
            ),
        }
        if domain not in sqls:
            raise HTTPException(404, "Domínio de exportação desconhecido.")
        statement, extra = sqls[domain]
        query, args = scope.query(statement)
        cursor = db.execute(query + " LIMIT ?", [*args, *extra, MAX_EXPORT + 1])
        columns = [description[0] for description in cursor.description]
        values = cursor.fetchall()
        if len(values) > MAX_EXPORT:
            raise HTTPException(413, "Use filtros para reduzir a exportação.")
        source = db.execute("SELECT source FROM meta.run").fetchone()[0]

        def safe_csv(value):
            if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
                return "'" + value
            return value

        def chunks():
            buffer = io.StringIO()
            writer = csv.writer(buffer)
            writer.writerow(["source", *columns])
            yield buffer.getvalue()
            for start in range(0, len(values), 1000):
                buffer.seek(0)
                buffer.truncate()
                for row in values[start : start + 1000]:
                    writer.writerow([source, *(safe_csv(value) for value in row)])
                yield buffer.getvalue()

        return StreamingResponse(
            chunks(),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{domain}.csv"'},
        )

    if static.is_dir():
        app.mount("/", StaticFiles(directory=static, html=True), name="web")
    return app


app = create_app()
