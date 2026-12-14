"""Scoped commercial metrics. Cross-grain measures aggregate independently."""

from datetime import date, timedelta

from pydantic import BaseModel, Field, model_validator

from mavih.sources import CATEGORIES


class Scope(BaseModel):
    start: date | None = None
    end: date | None = None
    state: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")
    category: str | None = Field(default=None, min_length=1, max_length=80)

    @model_validator(mode="after")
    def ordered_dates(self):
        if self.start and self.end and self.start > self.end:
            raise ValueError("start must precede or equal end")
        return self

    def query(self, statement):
        conditions, parameters = ["true"], []
        for column, operator, value in (
            ("purchase_date", ">=", self.start),
            ("purchase_date", "<=", self.end),
            ("state", "=", self.state),
        ):
            if value is not None:
                conditions.append(f"{column} {operator} ?")
                parameters.append(value)
        category = "WHERE category = ?" if self.category else ""
        if self.category:
            parameters.append(self.category)
        order_gate = "WHERE order_id IN (SELECT order_id FROM scoped_items)" if self.category else ""
        ctes = f"""WITH period_orders AS (
            SELECT * FROM gold.fact_orders WHERE {" AND ".join(conditions)}
        ), scoped_items AS (
            SELECT i.* FROM gold.sales_items i JOIN period_orders o USING(order_id) {category}
        ), scoped_orders AS (
            SELECT * FROM period_orders {order_gate}
        ), sales AS (SELECT * FROM scoped_items WHERE commercial)
        """
        return ctes + statement, parameters


def rows(db, statement, params=None, scope=None):
    if scope is not None:
        statement, params = scope.query(statement)
    cursor = db.execute(statement, params or [])
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]


def label(category):
    return CATEGORIES.get(category, category.replace("_", " ").capitalize())


def options(db):
    source = rows(db, "SELECT source, built_at::VARCHAR AS built_at FROM meta.run")[0]
    period = rows(db, "SELECT min(purchase_date) AS start, max(purchase_date) AS end FROM gold.fact_orders")[
        0
    ]
    return {
        **source,
        **period,
        "categories": [
            dict(value=r["category"], label=label(r["category"]))
            for r in rows(db, "SELECT category FROM gold.dim_category ORDER BY 1")
        ],
        "states": [r["state"] for r in rows(db, "SELECT state FROM gold.dim_location ORDER BY 1")],
    }


def executive(db, scope):
    result = rows(
        db,
        """SELECT
        (SELECT coalesce(sum(price),0) FROM sales) AS revenue,
        (SELECT coalesce(sum(freight),0) FROM sales) AS freight,
        (SELECT count(*) FROM sales) AS items,
        (SELECT count(*) FROM scoped_orders WHERE commercial) AS orders,
        (SELECT count(DISTINCT customer_key) FROM scoped_orders WHERE commercial) AS customers,
        (SELECT count(*) FROM (SELECT customer_key FROM scoped_orders WHERE commercial
                               GROUP BY 1 HAVING count(*) > 1)) AS recurring,
        (SELECT count(*) FROM scoped_orders WHERE status='canceled') AS canceled,
        (SELECT coalesce(sum(payment_value), 0) FROM gold.fact_payments WHERE order_id IN
            (SELECT order_id FROM scoped_orders WHERE commercial)) AS payments,
        (SELECT avg(score) FROM gold.order_service WHERE order_id IN
            (SELECT order_id FROM scoped_orders WHERE commercial)) AS rating,
        (SELECT avg((delay_days > 0)::INT) FROM gold.order_service WHERE order_id IN
            (SELECT order_id FROM scoped_orders WHERE commercial)) AS late_rate
        """,
        scope=scope,
    )[0]
    result["ticket"] = float(result["revenue"]) / result["orders"] if result["orders"] else None
    observed = rows(db, "SELECT min(date_key) AS lo, max(date_key) AS hi FROM gold.dim_date")[0]
    start = max(scope.start or observed["lo"], observed["lo"])
    end = min(scope.end or observed["hi"], observed["hi"])
    result["growth"] = None
    if start <= end and start > date.min + (end - start):
        previous_start = start - (end - start) - timedelta(days=1)
        previous_end = start - timedelta(days=1)
        earlier = scope.model_copy(update={"start": previous_start, "end": previous_end})
        if observed["lo"] <= previous_start:
            before = rows(db, "SELECT sum(price) AS revenue FROM sales", scope=earlier)[0]["revenue"]
            if before:
                result["growth"] = float(result["revenue"] / before - 1)
    return result


def series(db, scope):
    return scoped(
        db,
        """
        , months AS (
            SELECT date_trunc('month', date_key)::DATE AS period FROM gold.dim_date
            WHERE date_key >= coalesce(?::DATE, date_key) AND date_key <= coalesce(?::DATE, date_key)
            GROUP BY 1
        ), monthly AS (
            SELECT date_trunc('month', purchase_date)::DATE AS period, sum(price) AS revenue,
                   count(*) AS items FROM sales GROUP BY 1
        ), monthly_orders AS (
            SELECT date_trunc('month', purchase_date)::DATE AS period, count(*) AS orders
            FROM scoped_orders WHERE commercial GROUP BY 1
        )
        SELECT period, coalesce(revenue, 0) AS revenue, coalesce(items, 0) AS items, coalesce(orders, 0) AS orders
        FROM months LEFT JOIN monthly USING(period) LEFT JOIN monthly_orders USING(period) ORDER BY 1""",
        scope,
        [scope.start, scope.end],
    )


def categories(db, scope):
    result = rows(
        db,
        """SELECT category, sum(price) AS revenue, count(*) AS items,
                      count(DISTINCT order_id) AS orders FROM sales GROUP BY 1 ORDER BY revenue DESC, 1""",
        scope=scope,
    )
    return [{**row, "name": label(row["category"])} for row in result]


def regions(db, scope):
    return rows(
        db,
        """SELECT state, sum(price) AS revenue, count(*) AS items,
                     count(DISTINCT order_id) AS orders FROM sales GROUP BY 1 ORDER BY revenue DESC, 1""",
        scope=scope,
    )


PRODUCTS = """
, ranked AS (
    SELECT product_id, any_value(category) AS category, count(*) AS items, sum(price) AS revenue,
           count(DISTINCT order_id) AS orders FROM sales GROUP BY 1
), cumulative AS (
    SELECT *, sum(revenue) OVER (ORDER BY revenue DESC, product_id ROWS UNBOUNDED PRECEDING) AS cumulative,
           sum(revenue) OVER () AS total FROM ranked
)
SELECT product_id, category, items, revenue, orders,
       revenue / nullif(total, 0) AS share, cumulative / nullif(total, 0) AS cumulative_share,
       CASE WHEN total = 0 THEN NULL WHEN (cumulative - revenue) / total < 0.8 THEN 'A'
            WHEN (cumulative - revenue) / total < 0.95 THEN 'B' ELSE 'C' END AS abc
FROM cumulative ORDER BY revenue DESC, product_id
"""

CUSTOMERS = """
, customer_orders AS (
    SELECT o.customer_key, o.order_id, o.purchase_date, coalesce(sum(i.price), 0) AS value
    FROM scoped_orders o LEFT JOIN sales i USING(order_id) WHERE o.commercial GROUP BY 1,2,3
), gaps AS (
    SELECT *, date_diff('day', lag(purchase_date) OVER
        (PARTITION BY customer_key ORDER BY purchase_date, order_id), purchase_date) AS gap
    FROM customer_orders
)
SELECT customer_key, max(purchase_date) AS last_purchase, count(*) AS frequency,
       sum(value) AS monetary, avg(gap) AS days_between,
       date_diff('day', max(purchase_date), least(?::DATE, (SELECT max(date_key) FROM gold.dim_date)))
           AS recency
FROM gaps GROUP BY 1 ORDER BY monetary DESC, customer_key
"""


def customer_rows(db, scope, page=None):
    return (
        paged(db, CUSTOMERS, scope, [scope.end], page) if page else scoped(db, CUSTOMERS, scope, [scope.end])
    )


def scoped(db, sql, scope, extra=None):
    query, args = scope.query(sql)
    return rows(db, query, [*args, *(extra or [])])


def paged(db, sql, scope, extra, page):
    query, args = scope.query(sql)
    params = [*args, *extra]
    index, size = page
    data = rows(db, query + " LIMIT ? OFFSET ?", [*params, size + 1, (index - 1) * size])
    return dict(rows=data[:size], page=index, size=size, has_next=len(data) > size)


def cohorts(db, scope):
    # A cohort is defined from the complete observed history, independent of report filters.
    return rows(
        db,
        """
        , first_purchase AS (
            SELECT customer_key, date_trunc('month', min(purchase_date))::DATE AS cohort
            FROM gold.fact_orders WHERE commercial GROUP BY 1
        ), sizes AS (SELECT cohort, count(*) AS cohort_size FROM first_purchase GROUP BY 1)
        SELECT f.cohort, date_diff('month', f.cohort, o.purchase_date) AS month_index,
               count(DISTINCT o.customer_key) AS active, s.cohort_size,
               count(DISTINCT o.customer_key)/s.cohort_size AS retention
        FROM scoped_orders o JOIN first_purchase f USING(customer_key) JOIN sizes s USING(cohort)
        WHERE o.commercial GROUP BY 1,2,4 ORDER BY 1,2""",
        scope=scope,
    )


def basket(db, scope, support=0.01, confidence=0.1):
    # Filter the resulting rules by category, preserving complete baskets in the region/date population.
    population = scope.model_copy(update={"category": None})
    context = rows(
        db,
        """SELECT count(*) AS transactions, count(*) FILTER (WHERE groups > 1) AS multicategory,
                  count(*) FILTER (WHERE items > 1) AS multi_item
           FROM (SELECT count(DISTINCT category) AS groups, count(*) AS items FROM sales GROUP BY order_id)""",
        scope=population,
    )[0]
    rules = scoped(
        db,
        """
        , baskets AS (SELECT DISTINCT order_id, category FROM sales WHERE category <> 'sem_categoria'),
        singleton AS (SELECT category, count(*) AS n FROM baskets GROUP BY 1),
        total AS (SELECT count(DISTINCT order_id) AS n FROM sales),
        pairs AS (
            SELECT a.category AS antecedent, b.category AS consequent, count(*) AS together
            FROM baskets a JOIN baskets b USING(order_id)
            WHERE a.category <> b.category GROUP BY 1,2
        ), scores AS (
            SELECT antecedent, consequent, together, together / t.n AS support,
                   together / a.n AS confidence, together::DOUBLE * t.n / (a.n::DOUBLE * b.n) AS lift
            FROM pairs JOIN singleton a ON a.category=antecedent
            JOIN singleton b ON b.category=consequent CROSS JOIN total t
        )
        SELECT * FROM scores WHERE support >= ? AND confidence >= ? AND together >= 5
        AND (?::VARCHAR IS NULL OR antecedent = ? OR consequent = ?)
        ORDER BY lift DESC, together DESC, antecedent, consequent LIMIT 100""",
        population,
        [support, confidence, scope.category, scope.category, scope.category],
    )
    return {**context, "rules": rules}


def logistics(db, scope):
    query = """
        , logistics AS (SELECT s.* FROM gold.order_service s JOIN scoped_orders o USING(order_id)
                       WHERE o.commercial AND o.status = 'delivered')
        """
    stats = rows(
        db,
        query
        + """SELECT count(delivery_days) AS deliveries, avg(processing_days) AS processing_days,
                avg(delivery_days) AS delivery_days, quantile_cont(delivery_days,0.9) AS p90,
                avg((delay_days > 0)::INT) AS late_rate, avg(delay_days) AS mean_delay,
                corr(delivery_days, score) AS correlation,
                count(*) FILTER (WHERE delivery_days IS NOT NULL AND score IS NOT NULL) AS scored
                FROM logistics""",
        scope=scope,
    )[0]
    if stats["correlation"] is not None and not -1 <= stats["correlation"] <= 1:
        stats["correlation"] = None
    region = rows(
        db,
        query
        + """SELECT state, count(delivery_days) AS deliveries, avg(delivery_days) AS days,
                  avg((delay_days > 0)::INT) AS late_rate FROM logistics GROUP BY 1 ORDER BY deliveries DESC, 1""",
        scope=scope,
    )
    by_category = rows(
        db,
        query
        + """, pairs AS (SELECT DISTINCT order_id, category FROM sales)
        SELECT category, count(delay_days) AS deliveries, avg((delay_days > 0)::INT) AS late_rate
        FROM logistics JOIN pairs USING(order_id) GROUP BY 1 HAVING count(delay_days)>0
        ORDER BY late_rate DESC, deliveries DESC, 1""",
        scope=scope,
    )
    distribution = rows(
        db,
        query
        + """SELECT floor(delivery_days / 5)::INT * 5 AS days, count(*) AS orders
                        FROM logistics WHERE delivery_days IS NOT NULL GROUP BY 1 ORDER BY 1""",
        scope=scope,
    )
    return dict(summary=stats, regions=region, categories=by_category, distribution=distribution)
