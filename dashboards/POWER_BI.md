# Especificação Power BI Desktop

Execute na raiz com o warehouse selecionado pela variável `MAVIH_DB`.

```sh
.venv/bin/python -m mavih.cli export-bi
```

O comando grava CSVs em `data/processed/power-bi/`. **Get Data → Text/CSV**
permite carregar as tabelas. Importe UTF-8 com vírgula e aplique localidade
English (United States) aos decimais com ponto. Configure moeda BRL no modelo.
Atribua tipo Date à dimensão de data e ao campo `purchase_date`. Desative Auto
date/time, marque `dim_date` como tabela de datas e oculte as chaves técnicas
na exibição de relatório. Confira o perfil em `meta_run`.

## Relacionamentos

Renomeie as tabelas importadas retirando o prefixo `gold_`. Use filtro
unidirecional de 1 para N.

| Lado 1 | Lado N |
|---|---|
| dim_date[date_key] | fact_orders[purchase_date] |
| dim_location[state] | fact_orders[state] |
| dim_customer[customer_key] | fact_orders[customer_key] |
| fact_orders[order_id] | fact_order_items[order_id] |
| fact_orders[order_id] | fact_payments[order_id] |
| fact_orders[order_id] | fact_reviews[order_id] |
| dim_seller[seller_id] | fact_order_items[seller_id] |
| dim_category[category] | dim_product[category] |
| dim_product[product_id] | fact_order_items[product_id] |
| dim_payment_type[payment_type] | fact_payments[payment_type] |
| simulation_fact_production_costs[sku] | simulation_fact_inventory[sku] |

O segmento de categoria chega a itens diretamente. Use `TREATAS` e ordens
dos itens elegíveis nas medidas de pedidos inteiros sob filtro de categoria.
Mantenha fatos de estoque no modelo separado ou em uma página com slicers próprios.
[Modelo e campos](../docs/DATA_DICTIONARY.md) · [Medidas DAX](measures.dax)

## Páginas

| Página | Visuais | Verificação |
|---|---|---|
| Executiva | KPIs, linha mensal, ranking de categorias, tabela de UFs | Receita, frete, pagamentos e ticket conferidos na API com os mesmos filtros |
| Clientes | Clientes, recorrência, ranking e retenção mensal | Coorte por primeira compra persistente, com a consulta em `sql/customers.sql` |
| Produtos | Vendas por categoria, ranking, acumulado e ABC | Aplicar receita acumulada em ordem decrescente com desempate por SKU |
| Logística | P90, atraso e distribuição de notas por condição de atraso | Comparar com `sql/logistics.sql` ou mart dbt `bi.review_service` |
| Operação sintética | Saldo, custos, consumo e contribuição simulada | Identificar título, perfil sintético e janela de inventário |

O Power BI Desktop requer Windows. Os recursos desta pasta são instruções
reproduzíveis e código para construir o relatório. A validação desta execução
cobriu a geração dos CSVs e consultas, com validação do relatório nativo pendente.

## Integração real executada

Os CSVs Olist foram gerados em `data/processed/power-bi/olist/`. Reproduza com
`MAVIH_DB=data/processed/olist.duckdb .venv/bin/python -m mavih.cli export-bi --output data/processed/power-bi/olist`.
No Desktop, valide o modelo sem filtros contra R$ 13.494.400,74 em produtos,
R$ 2.241.126,29 em frete, R$ 15.739.137,01 em pagamentos e 98.207 pedidos
comerciais. A medida de recorrência deve mostrar 2.888 clientes.
A diferença entre pagamentos, receita e frete deve ser R$ 3.609,98 antes de
filtrar itens. Essa última medida fica vazia quando o contexto restringe itens
por categoria, produto ou vendedor. Importe a dimensão de CEP em uma página de qualidade geográfica
se necessário. As relações comerciais existentes usam UF do cliente.

Após configurar as relações, cole as medidas em **Modelagem → Nova medida**.
Compare a página executiva com a API em um filtro de UF e categoria.
Mantenha as páginas de simulação com o campo `data_source=simulation` visível.
Salve e valide localmente no Power BI Desktop antes de distribuir o relatório.
[Reconciliação](../sql/reconciliation.sql) · [Resultados Olist](../reports/REAL_DATA_FINDINGS.md)

Na preparação dos tipos, marque `fact_orders[commercial]` como verdadeiro/falso.
Use `data_source` para verificar a origem em cada exportação.
