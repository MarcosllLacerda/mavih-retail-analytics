-- Pergunta: qual é o volume transacionado por meio de pagamento e mês?
SELECT date_trunc('month', o.purchase_date)::DATE AS month, p.payment_type,
       count(DISTINCT p.order_id) AS orders, sum(p.payment_value) AS payment_total
FROM gold.fact_payments p JOIN gold.fact_orders o USING (order_id)
WHERE o.commercial GROUP BY 1,2 ORDER BY 1,3 DESC,2;
