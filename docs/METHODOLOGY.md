# Metodologia analítica

| Indicador | Definição |
|---|---|
| Receita de produtos | Preço somado por linha dos itens comerciais com chaves válidas |
| Frete | Frete dos mesmos itens |
| Pedidos e clientes | Pedido comercial distinto e consumidores persistentes distintos |
| Pagamento | Soma dos registros de pagamento dos pedidos comerciais elegíveis |
| Ticket médio | Receita de produtos ÷ pedidos comerciais, inclusive pedidos sem item válido |
| Crescimento | Receita do filtro ÷ receita da janela anterior de mesma duração − 1. Requer janela anterior integral e receita maior que zero |
| Recorrência | Clientes com pelo menos dois pedidos no recorte |
| Avaliação média | Média entre pedidos da nota média de avaliações de cada pedido |
| Atraso | Entrega real após a data civil estimada, entre pedidos com datas utilizáveis |

Filtro de categoria restringe itens e localiza pedidos que contêm a categoria.
Medidas de pagamento, satisfação e contagem de pedidos representam o pedido
inteiro. Totais de linhas por categoria podem ser sobrepostos para pedidos
multicategoria. Margem e lucro são calculados somente na operação sintética.

## Produtos e clientes

A curva ABC usa receita acumulada com classe A até cruzar 80%, B até cruzar
95% e C para os demais. O produto que cruza o limiar permanece na classe
em que entrou. Empates usam o identificador do produto. A concentração regional
está em `sql/products.sql`.

RFM usa dias desde a última compra até o fim do recorte ou da fonte, quantidade de
pedidos e receita de itens. Os escores 1–5 usam quintis e preservam empates.
Compra única recebe um grupo próprio. Campeões exigem R/F/M ≥ 4. Clientes
recorrentes com R ≤ 2 ficam em risco. K-Means compara k de 2 a 4 após
`log1p` e padronização, com silhouette em uma amostra comum de até 2.000 clientes. O ajuste usa até
10.000 clientes, com atribuição de grupos a todos os elegíveis. Segmentos descrevem o recorte e não estimam CLV.

Coortes usam o mês da primeira compra observada no histórico completo. A
retenção divide compradores ativos no mês de idade pelo tamanho original da
coorte. Com filtros, o numerador representa a atividade filtrada. Ausência de
linha pode representar ausência de atividade ou janela ainda indisponível.
Tempos entre compras são calculados com `lag` e podem ser zero.

Cestas são pedidos comerciais com itens, deduplicados por categoria. Pares
direcionais são enumerados por SQL, uma busca exata de itemsets de tamanho dois.
Suporte usa todos os pedidos com itens, confiança usa as cestas do antecedente
e lift compara a confiança com a prevalência do consequente. A publicação
padrão exige ≥ 1% de suporte, ≥ 10% de confiança e pelo menos 5 cestas.
Categorias desconhecidas contam no denominador. O filtro por categoria
seleciona regras depois de calcular suporte e confiança com cestas completas. Lift alto merece revalidação
em uma janela independente antes de testar ofertas.

## Previsão e logística

A série agrega semanas completas de segunda a domingo e inclui zeros dentro da
janela observada. A rotina compara valor anterior, média das últimas quatro
semanas, suavização simples com α = 0,35 e naive anual quando todas as janelas
têm pelo menos 52 semanas de treino. Treinos expansivos terminam antes de cada
janela de validação. A seleção usa menor MAE em desenvolvimento, com RMSE como
desempate. As últimas semanas completas, em número igual ao horizonte,
formam o teste final reservado. O vencedor e o ingênuo são avaliados no
teste. O vencedor é reajustado no recorte completo para projetar. O padrão
Olist considera janeiro de 2017 a agosto de 2018 porque os meses de borda
têm cobertura esparsa. WAPE é
`Σ|erro| / Σrealizado`, omitido quando a soma é zero. Faixas são quantis
empíricos 10% e 90% dos erros por passo quando há ao menos seis janelas. Elas
não têm cobertura futura calibrada. A tendência compara as últimas oito
semanas com as oito anteriores. As projeções são retrospectivas.

O tempo de processamento mede aprovação até entrega à transportadora e o
tempo de entrega mede compra até entrega ao cliente. A diferença para o prazo
estimado usa dias civis. Pearson compara prazo e avaliação média nos pares
válidos. É uma associação descritiva, sujeita a fatores regionais e comerciais.

## Operação sintética

Giro = unidades vendidas ÷ estoque médio do período. Cobertura = saldo final ÷
demanda média diária observada. Consumo = unidades vendidas × material unitário.
Estoque de segurança = teto(1,645 × desvio diário × √lead time). Ponto de
reposição = teto(demanda diária × lead time) + segurança. Quando saldo ≤ ponto,
a sugestão cobre o ponto mais sete dias, descontando saldo. A política supõe
lead time constante, sem pedidos de compra pendentes. Vendas observadas ficam
censuradas pela disponibilidade e podem subestimar demanda e estoque de segurança.

Receita do cenário = preço × (1 − desconto/100) × volume. Lucro bruto
subtrai custo de produção. Contribuição subtrai despesas variáveis. Resultado
operacional subtrai custos fixos. Ponto de equilíbrio arredonda para cima
`custos fixos ÷ contribuição unitária`, quando a contribuição unitária é positiva.
