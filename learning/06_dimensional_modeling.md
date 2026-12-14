# 06 · Modelagem dimensional

`fact_orders` tem um registro por pedido. `fact_order_items` tem um por
unidade de item e `fact_payments` tem um por registro de pagamento. Se um pedido
tiver dois itens e dois pagamentos, a junção direta gera quatro linhas.
Some cada medida antes de combinar séries no grão comum.

`gold.order_service` agrega notas por pedido antes de associar prazo.
`gold.sales_items` usa atributos de dimensões 1:N. Especifique a chave e a
característica de cada join antes de escrever o SELECT. [Dicionário](../docs/DATA_DICTIONARY.md)
