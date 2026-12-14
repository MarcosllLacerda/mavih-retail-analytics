-- Pergunta: quanto da receita de cada UF se concentra nos primeiros produtos?
WITH regional AS (
    SELECT state, product_id, sum(price) AS revenue, count(*) AS items
    FROM gold.sales_items WHERE commercial GROUP BY 1,2
), ranked AS (
    SELECT *, row_number() OVER (PARTITION BY state ORDER BY revenue DESC, product_id) AS rank,
           sum(revenue) OVER (PARTITION BY state ORDER BY revenue DESC, product_id) AS running_revenue,
           sum(revenue) OVER (PARTITION BY state) AS state_revenue
    FROM regional
)
SELECT *, running_revenue / nullif(state_revenue, 0) AS running_share
FROM ranked WHERE rank <= 10 ORDER BY state, rank;
