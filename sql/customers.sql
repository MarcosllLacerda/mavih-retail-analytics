-- Pergunta: qual proporção da coorte volta ao longo do histórico observado?
WITH first_order AS (
    SELECT customer_key, date_trunc('month', min(purchase_date))::DATE AS cohort
    FROM gold.fact_orders WHERE commercial GROUP BY 1
), cohorts AS (
    SELECT cohort, count(*) AS cohort_size FROM first_order GROUP BY 1
), activity AS (
    SELECT c.cohort, date_diff('month', c.cohort, o.purchase_date) AS age,
           count(DISTINCT o.customer_key) AS active_customers
    FROM gold.fact_orders o JOIN first_order c USING (customer_key)
    WHERE o.commercial GROUP BY 1, 2
)
SELECT a.*, c.cohort_size, a.active_customers / c.cohort_size AS retention
FROM activity a JOIN cohorts c USING (cohort)
ORDER BY cohort, age;
