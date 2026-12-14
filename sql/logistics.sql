-- Pergunta: como o prazo e a nota variam com a condição de atraso?
SELECT state, delay_days > 0 AS late, count(*) AS delivered,
       avg(processing_days) AS mean_processing_days, avg(score) AS mean_score,
       quantile_cont(delivery_days, .5) AS p50_delivery,
       quantile_cont(delivery_days, .9) AS p90_delivery
FROM gold.order_service
WHERE commercial AND status='delivered' AND delay_days IS NOT NULL
GROUP BY 1, 2 ORDER BY 1, 2;
