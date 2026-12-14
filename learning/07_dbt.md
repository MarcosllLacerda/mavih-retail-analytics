# 07 · dbt Core

O projeto dbt declara `sales_items` e `order_service` como sources.
`daily_commerce` materializa uma tabela por dia a partir de itens comerciais.
`review_service` preserva pedidos entregues e calcula o indicador de atraso.
`schema.yml` testa unicidade, campos obrigatórios, domínio e relacionamento.

Crie o ambiente opcional seguindo o README e execute `sh scripts/run_dbt.sh`.
Observe o resultado de cada teste e abra o schema `bi` na cópia do warehouse.
O pipeline de origem é executado pelo Python para controlar ingestão e
publicação do arquivo. [Modelos](../dbt/models/schema.yml)
