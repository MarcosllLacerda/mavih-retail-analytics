-- Pergunta: como mudaram receita, volume e participação acumulada ao longo do tempo?
WITH months AS (
    SELECT date_trunc('month', date_key)::DATE AS month FROM gold.dim_date GROUP BY 1
), sold AS (
    SELECT date_trunc('month', purchase_date)::DATE AS month,
           sum(price) AS product_revenue, sum(freight) AS freight,
           count(*) AS item_units, count(DISTINCT order_id) AS orders_with_items
    FROM gold.sales_items
    WHERE commercial
    GROUP BY 1
), joined AS (
    SELECT m.month, coalesce(s.product_revenue, 0) AS product_revenue,
           coalesce(s.freight, 0) AS freight, coalesce(s.item_units, 0) AS item_units,
           coalesce(s.orders_with_items, 0) AS orders_with_items
    FROM months m LEFT JOIN sold s USING (month)
)
SELECT *, sum(product_revenue) OVER (ORDER BY month ROWS UNBOUNDED PRECEDING) AS observed_running_total,
       product_revenue / nullif(lag(product_revenue) OVER (ORDER BY month), 0) - 1 AS mom_growth
FROM joined ORDER BY month;
