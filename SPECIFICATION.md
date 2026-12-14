# Especificação

O Mavih transforma dados de comércio eletrônico em análises comerciais reproduzíveis.
O perfil Olist interpreta o histórico de pedidos, itens, pagamentos e avaliações.
O perfil de demonstração exercita o mesmo contrato com transações determinísticas.
Custos, capacidade e estoque usam um conjunto sintético independente.

Usuários podem filtrar por data de compra, UF do cliente e categoria. A categoria
seleciona itens e os pedidos que os contêm. Métricas no grão pedido contam cada
pedido uma vez. A receita de produtos exclui frete, cancelamentos e pedidos
indisponíveis. Pagamentos e avaliações continuam no grão de suas origens.

O pipeline deve falhar quando arquivos, esquema ou granularidade essencial forem
inválidos. Registros inválidos ou órfãos são contabilizados. O app apresenta
origem, filtros, estados sem dados, paginação e exportação CSV.
