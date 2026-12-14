# 05 · Data warehouse

DuckDB executa SQL analítico e grava os schemas em um arquivo, suficiente para
o fluxo local reproduzível. A API abre conexões somente de leitura. Os dados
podem crescer sem exigir infraestrutura de um servidor de banco nesta etapa.

Experimente `EXPLAIN SELECT sum(price) FROM gold.sales_items WHERE commercial`.
Identifique filtro, joins e agregação. Compare o plano com consulta sobre
`fact_order_items` sem atributos do pedido. [SQL da Gold](../mavih/warehouse/gold.sql)
