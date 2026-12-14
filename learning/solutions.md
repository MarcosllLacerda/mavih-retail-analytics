# Soluções

1. Use `SELECT dataset, raw_rows = invalid_rows + duplicate_rows + silver_rows AS ok FROM meta.quality`.
2. Use `SELECT sum(price) FILTER (WHERE state='SP') / nullif(sum(price),0) FROM gold.sales_items WHERE commercial`.
   Compare com R$ 509.958,37 ÷ R$ 1.187.712,95 para a geração padrão.
3. Use `SELECT category, count(DISTINCT product_id), sum(price) FROM gold.sales_items WHERE commercial GROUP BY 1 ORDER BY 3 DESC`.
4. Para um pedido com dois registros em cada fato, cada item aparece em duas
   combinações. Some o item por pedido antes de associar pagamentos e use o
   mesmo procedimento no outro fato.
5. Preço efetivo R$ 90 e margem unitária de contribuição R$ 50. Dividir R$ 100
   por R$ 50 resulta em duas unidades.
6. Compare cada saída de `scripts/train.sh` primeiro dentro do mesmo horizonte.
   A persistência do último valor ou a média recente pode perder precisão de
   forma diferente conforme o passo futuro aumenta.
7. Cruze o mês de origem com `month_index`. Use `gold.dim_date` para limitar
   células ao último mês observado e assinale explicitamente o mês parcial.
   Dentro da janela observável, complete células ausentes com retenção zero
   quando o filtro e a cobertura da fonte permitirem essa interpretação.
