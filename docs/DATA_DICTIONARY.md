# Dicionário de dados

| Tabela | Grão e chave | Campos e origem |
|---|---|---|
| `gold.dim_customer` | Consumidor, `customer_key` | `customers.customer_unique_id`. `sample_order_customer_id` é um identificador ilustrativo de pedido. |
| `gold.dim_product` | SKU, `product_id` | `products.product_id`, `product_category_name` → `category`, com fallback `sem_categoria`. |
| `gold.dim_category` | Categoria, `category` | Categorias distintas de produto. |
| `gold.dim_seller` | Vendedor, `seller_id` | Chave, cidade e UF de `sellers`. |
| `gold.dim_location` | UF, `state` | UF do endereço de compra em `customers`. |
| `gold.dim_date` | Dia, `date_key` | Calendário contínuo entre a primeira e a última compra. Ano, mês e semana ISO. |
| `gold.dim_payment_type` | Meio, `payment_type` | Valores observados em `order_payments`. |
| `gold.fact_orders` | Pedido, `order_id` | Join com `customers.customer_id` para chave persistente e UF. Data derivada da compra. Datas de aprovação, envio e entrega vêm de `orders`. `commercial` exclui `canceled` e `unavailable`. |
| `gold.fact_order_items` | Item, `(order_id,item_id)` | `order_items`. Produto, vendedor, preço bruto e frete em BRL. Uma linha representa uma unidade. |
| `gold.fact_payments` | Registro de pagamento, `(order_id,payment_sequential)` | `order_payments`. Meio, número de prestações e valor transacionado. |
| `gold.fact_reviews` | Avaliação vinculada a pedido, `(review_id,order_id)` | `order_reviews`. Nota 1–5, datas de criação e resposta. Conflitos de chave preferem a resposta mais recente. |
| `simulation.fact_inventory` | SKU × dia, `(sku,day)` | Estoques inicial/final, recebimento e unidades vendidas gerados localmente. |
| `simulation.fact_production_costs` | SKU, `sku` | SKU, produto, categoria, material, consumo unitário, custo, preço, despesa variável, custo fixo, capacidade e lead time. |
| `meta.quality` | Dataset na última carga, `dataset` | Contagens por tabela e hash do arquivo. Órfãos são linhas Silver sem relação dimensional na Gold. |

## Relações

`dim_customer.customer_key`, `dim_location.state` e `dim_date.date_key`
relacionam-se a `fact_orders` por cliente, UF e data de compra. `dim_product`
e `dim_seller` relacionam-se a `fact_order_items`. `dim_category` é o pai de
`dim_product`. `dim_payment_type` relaciona-se a `fact_payments`.
O pedido é a chave de ligação dos três fatos filhos. As views analíticas
mantêm fluxos separados para impedir a multiplicação dos valores.

Os campos de data opcionais permanecem nulos quando vazios ou não convertíveis.
Os fatos monetários excluem valores negativos e chaves inválidas. A janela
de faturamento usa a data da compra, inclusive nos marcadores de mês.

## Campos e tabelas da integração Olist

- `gold.dim_category.category_english` vem do CSV de tradução. A chave da
  categoria continua sendo o valor original em português normalizado.
- `gold.dim_postal_area` tem grão (prefixo de CEP, UF). As coordenadas são
  medianas das observações Silver válidas. `meta.geo_coverage` descreve
  correspondências por fonte de cliente e vendedor. A dimensão de CEP fica
  separada do cálculo de vendas por UF.
- `meta.column_quality` separa valores ausentes na Bronze de falhas de
  conversão por coluna do contrato. `meta.olist_source` registra os ZIPs.
- A exportação para Power BI acrescenta `data_source` a cada linha. `olist`
  identifica dimensões e fatos reais, e `simulation` identifica estoque e custos.
