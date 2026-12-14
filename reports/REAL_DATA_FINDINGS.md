# Diagnóstico comercial do Olist

## Escopo e resumo executivo

A análise usa os nove CSVs enviados em dois ZIPs do **Brazilian E-Commerce Public Dataset by Olist**. O histórico de compra vai de **04/09/2016 a 17/10/2018**. Foram lidas **1.550.922 linhas** na Bronze e mantidas **1.289.091** na Silver. A geolocalização respondeu pelas 261.831 duplicatas removidas. Os fatos comerciais passaram pela reconciliação em duas cargas independentes.

| Indicador | Histórico integral |
|---|---:|
| Pedidos de origem | 99.441 |
| Pedidos comerciais | 98.207 |
| Clientes comerciais distintos | 94.990 |
| Clientes com mais de um pedido comercial | 2.888 (3,04%) |
| Itens comerciais com chave válida | 112.101 |
| Receita bruta de produtos | R$ 13.494.400,74 |
| Frete registrado | R$ 2.241.126,29 |
| Pagamentos registrados | R$ 15.739.137,01 |
| Ticket médio de produtos | R$ 137,41 |
| Pedidos cancelados | 625 |

A definição comercial exclui 625 pedidos cancelados e 609 indisponíveis. Inclui os demais status, inclusive pedidos ainda sem confirmação de entrega. O ticket divide preço bruto dos itens por todos os pedidos comerciais, incluindo oito pedidos sem item associado. A diferença líquida entre pagamento e preço mais frete foi de **R$ 3.609,98** em 583 pedidos com divergência. Um pedido comercial ficou sem registro de pagamento. A diferença merece análise de transação. A base carece de custos para estimar margem real. [Reconciliação](../sql/reconciliation.sql) · [Auditoria agregada](../scripts/audit_olist.py)

## Composição, evolução e geografia

| Líderes de categoria | Receita de produtos | Itens |
|---|---:|---:|
| Beleza e saúde | R$ 1.255.695,13 | 9.634 |
| Relógios e presentes | R$ 1.198.185,21 | 5.970 |
| Cama, mesa e banho | R$ 1.035.964,06 | 11.097 |

As três categorias concentram **25,86%** da receita. São Paulo responde por **38,27%**, com R$ 5.163.867,22 em produtos, seguido de RJ (R$ 1.811.623,42) e MG (R$ 1.573.508,20). A análise regional usa a UF registrada no pedido. O cruzamento separado por CEP prefixo e UF encontrou cobertura de 99.162 de 99.441 registros de clientes e 3.053 de 3.095 vendedores.

Novembro de 2017 teve a maior receita mensal, **R$ 1.003.862,14**. Setembro e outubro de 2018 contêm, respectivamente, 16 e 4 pedidos de origem, com apenas um pedido comercial no conjunto dos dois meses. Essa escassez limita comparações temporais com os meses centrais. Um pico isolado tampouco estabelece sazonalidade anual. Para produtos, Q1 e Q3 do preço por item foram R$ 39,90 e R$ 134,90. A regra exploratória de 1,5 IQR sinalizou 8.349 itens acima de R$ 277,40, com máximo de R$ 6.735,00. Esses preços foram mantidos na receita. Cartão de crédito representou R$ 12.350.042,56 dos pagamentos comerciais. [Exploração](../notebooks/01_exploracao.ipynb) · [Série](../sql/commercial.sql) · [Produtos e UF](../sql/products.sql) · [Pagamentos](../sql/payments.sql)

## Clientes, coortes e cestas

| Segmento RFM | Clientes | Receita de produtos |
|---|---:|---:|
| Compra única | 92.102 | R$ 12.743.904,32 |
| Em risco | 1.026 | R$ 254.444,38 |
| Campeões | 961 | R$ 313.920,76 |
| Recorrentes | 901 | R$ 182.131,28 |

A coorte usa a primeira compra observada por `customer_unique_id`. Entre 88.488 clientes cuja primeira compra ficou entre janeiro de 2017 e julho de 2018, 427 voltaram no mês de calendário seguinte, ou **0,48%**. Essa taxa M1 ponderada mede atividade do mês seguinte. Os 3,04% de recorrência usam o histórico integral e incluem dois pedidos no mesmo mês ou compras com intervalos maiores. As coortes podem ser censuradas no início e no fim da base.

O K-Means obteve silhouette de **0,706** com dois grupos, ante 0,365 para três e 0,363 para quatro. O ajuste usou 10.000 clientes e a comparação interna usou uma amostra comum de 2.000. Os dois grupos reproduziram a divisão entre compra única e recompra no arquivo observado. A frequência média foi 1,00 versus 2,11. O maior silhouette pouco acrescentou à regra descritiva de frequência para esta base.

Das **98.199 cestas com itens**, 9.761 (9,94%) têm múltiplos itens e 785 (0,80%) têm múltiplas categorias. Nenhuma regra entre categorias atingiu simultaneamente suporte mínimo de 1%, confiança de 10% e cinco cestas em comum. Não há evidência nesse recorte para recomendar combos com base nessas regras. [Clientes e logística](../notebooks/02_clientes_logistica_previsao.ipynb) · [Coortes](../sql/customers.sql) · [RFM](../mavih/modeling.py) · [Cestas](../mavih/analytics.py)

## Logística e avaliações

Entre **96.470 entregas** com prazo calculável, **6.534 (6,77%)** ficaram após a data civil prometida. O prazo médio foi de **12,56 dias**, com P90 de **23,10 dias**. Entre entregas avaliadas, a nota média foi de **4,29** nas entregas no prazo e **2,27** nas atrasadas. A correlação entre prazo e nota foi −0,334 para 95.824 pares completos. Escritório e bebês tiveram taxas de 8,05% com mais de mil entregas em cada categoria. Áudio teve 11,78% com 348 entregas. Região, tipo de produto, vendedor e seleção de quem avaliou podem explicar parte das diferenças. A comparação é descritiva. [Logística](../sql/logistics.sql) · [Notebook](../notebooks/02_clientes_logistica_previsao.ipynb)

## Forecasting retrospectivo

A janela analítica foi fixada em janeiro de 2017 a agosto de 2018 após inspecionar o volume por mês. A série usa semanas completas de 02/01/2017 a 26/08/2018, com sete janelas móveis de quatro semanas no desenvolvimento e **30/07/2018 a 26/08/2018** reservados para teste. Seleção por MAE de desenvolvimento, com RMSE como desempate. O modelo final foi reajustado no recorte completo apenas para projeção retrospectiva a partir de 27/08/2018.

| Alvo | Modelo | MAE da seleção | RMSE da seleção | WAPE da seleção |
|---|---|---:|---:|---:|
| Unidades | Suavização exponencial | 269,59 | 369,43 | 15,25% |
| Unidades | Média móvel | 278,07 | 369,80 | 15,73% |
| Unidades | Ingênuo | 348,86 | 479,48 | 19,74% |
| Unidades | Ingênuo sazonal anual | 1.110,39 | 1.194,46 | 62,82% |
| Receita | Média móvel | R$ 33.457,44 | R$ 44.061,13 | 15,74% |
| Receita | Suavização exponencial | R$ 34.559,79 | R$ 44.812,40 | 16,26% |
| Receita | Ingênuo | R$ 43.160,72 | R$ 58.855,90 | 20,31% |
| Receita | Ingênuo sazonal anual | R$ 131.645,91 | R$ 139.720,48 | 61,95% |

| Alvo | Modelo no teste reservado | MAE | RMSE | WAPE |
|---|---|---:|---:|---:|
| Unidades | Suavização exponencial, selecionado | 513,06 | 521,52 | 26,43% |
| Unidades | Ingênuo, baseline | 402,00 | 445,70 | 20,71% |
| Receita | Média móvel, selecionado | R$ 70.769,60 | R$ 71.897,95 | 30,73% |
| Receita | Ingênuo, baseline | R$ 47.196,19 | R$ 62.006,81 | 20,49% |

O baseline venceu o teste nos dois alvos. Os vencedores de desenvolvimento ficam registrados para preservar a avaliação, sem reescolha pelo teste. As faixas usam quantis empíricos dos resíduos de desenvolvimento por passo e têm amostra pequena. O exercício é histórico e carece de validação com períodos mais recentes. [Modelagem](../mavih/modeling.py) · [Notebook](../notebooks/02_clientes_logistica_previsao.ipynb)

## Hipóteses para investigação

- Revisar pedidos com diferenças financeiras por meio de pagamento e status antes de utilizar pagamentos como referência contábil.
- Investigar etapas de expedição e entrega em estratos com volume suficiente, comparando UF, vendedor e categoria.
- Avaliar recompra por janela e categoria antes de testar ações de retenção, dada a proporção de clientes de compra única.
- Manter o ingênuo como comparador operacional e reavaliar previsões com vários testes recentes e custos de erro definidos.

A **Business Simulation — Mavih** usa outro contexto. Custos, margens, estoque e descontos ali calculados usam dados sintéticos e não representam a operação do Olist. [Fontes e direitos de uso](../DATA_SOURCES.md)
