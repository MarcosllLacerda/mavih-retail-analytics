# 03 · SQL

Em `commercial.sql`, `months` constrói uma sequência com base em `dim_date`.
`sold` agrega no mês antes do LEFT JOIN, que preserva os meses sem receita.
`lag` lê o mês precedente. `sum(...) OVER` acumula sem colapsar as linhas.
`nullif` evita divisão por zero. [Consulta mensal](../sql/commercial.sql)

Para responder quem lidera em cada UF, `products.sql` agrega SKU × UF e usa
`row_number() OVER (PARTITION BY state ...)`. Compare com o percentil
`quantile_cont(delivery_days, .9)` da logística. Ranking seleciona linhas de
um grupo. Percentil resume uma distribuição. [Produtos](../sql/products.sql)
· [Logística](../sql/logistics.sql)
