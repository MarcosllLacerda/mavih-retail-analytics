-- Pergunta: como a contribuição simulada varia por categoria a preços de referência?
SELECT category, sum(volume) AS units, round(sum(revenue), 2) AS revenue,
       round(sum(production_cost), 2) AS production_cost, round(sum(gross_profit), 2) AS gross_profit,
       round(sum(contribution), 2) AS contribution, round(sum(operating_result), 2) AS operating_result
FROM simulation.product_performance GROUP BY 1 ORDER BY contribution DESC, 1;
