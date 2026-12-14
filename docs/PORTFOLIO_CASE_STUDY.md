# Mavih Retail Analytics · Estudo de caso

## Problema de negócio

Como acompanhar vendas, recorrência e logística a partir de dados de
marketplace com diferentes granularidades? O objetivo foi construir um
warehouse auditável e transformar o histórico público do Olist em
indicadores de Data Analytics e Business Intelligence.

## Engenharia e qualidade

Dois arquivos ZIP forneceram os nove CSVs do Olist. O pipeline DuckDB
registrou SHA-256, validou esquemas, tipou campos, auditou ausências e
materializou fatos independentes para pedidos, itens, pagamentos e
avaliações. Pedidos e clientes usam as chaves de evento e consumidor
persistente conforme sua granularidade. As coordenadas foram agregadas por
prefixo de CEP e UF em uma tabela independente para evitar fan-out.
Duas cargas reconciliaram as contagens e assinaturas de 12 tabelas Gold.
[Fontes](../DATA_SOURCES.md) · [Auditoria técnica](TECHNICAL_AUDIT.md)

## Indicadores observados

O histórico tem **99.441 pedidos** de setembro de 2016 a outubro de 2018.
No escopo comercial, foram **98.207 pedidos**, **94.990 consumidores** e
**R$ 13,49 milhões em receita de produtos**. A reconciliação compara valores
de itens, frete e pagamentos separadamente. São Paulo respondeu por 38,27%
da receita de produtos, e beleza e saúde liderou as categorias.

A recompra observada no histórico foi de 3,04%. K-Means com dois grupos
alcançou silhouette de 0,706 e refletiu a separação entre compra única e
recompra. As cestas multicategoria foram raras, e nenhuma regra superou os
critérios mínimos adotados. Para entregas com prazo medido, 6,77% atrasaram.
Clientes que avaliaram entregas atrasadas deram nota média de 2,27, ante 4,29
quando o prazo foi cumprido. A relação é observacional e pode refletir
diferenças entre regiões, vendedores e produtos.

![Visão executiva do Mavih calculada sobre o Olist](olist-executivo.png)

## Validação preditiva e decisão

O backtesting manteve um teste final de quatro semanas fora da seleção.
A suavização exponencial foi selecionada para unidades e a média móvel
para receita. No teste final, o ingênuo teve menor WAPE nos dois alvos.
Esse resultado favorece testar um baseline defensável e medir sua
estabilidade antes de definir um modelo operacional. As projeções são
retrospectivas, a partir do recorte histórico validado. [Resultados e
comparação de modelos](../reports/REAL_DATA_FINDINGS.md)

## Aplicação em BI

FastAPI e React disponibilizam filtros e exportação, e o dbt produz marts
testados de comércio diário e serviço de entrega. O conjunto Power BI inclui
relacionamentos, dicionário e medidas DAX para reproduzir os indicadores.
A operação sintética de estoque e rentabilidade é identificada separadamente.

As prioridades de investigação são auditar divergências financeiras,
comparar prazos em estratos com volume suficiente e avaliar retenção com
janelas observáveis. Os resultados descrevem o dataset público, sem estimativa
de impacto comercial, custo ou desempenho atual. [Validação](../VALIDATION.md)
