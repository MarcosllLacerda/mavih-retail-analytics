# 17 · Laboratório com o Olist real

Use a base carregada pelas instruções de aquisição. O arquivo DuckDB tem
consultas SQL analíticas e o app consome o mesmo negócio em FastAPI.
[Ingestão](../DATA_SOURCES.md) · [Auditoria](../docs/TECHNICAL_AUDIT.md)

1. **Qualidade.** Some as linhas Bronze e Silver e agrupe as duplicatas por
   tabela em `meta.quality`. Resultado observado: 1.550.922 e 1.289.091
   linhas, com toda a deduplicação em geolocalização. Explique por que uma
   coordenada individual não deve ser juntada diretamente a pedidos.
2. **Receita.** Execute `sql/reconciliation.sql`. Separe preço, frete e
   pagamentos. O resíduo comercial observado foi R$ 3.609,98. Compare o
   número de transações divergentes antes de interpretar a diferença líquida.
3. **Clientes.** Calcule recompra agrupando `gold.fact_orders` por
   `customer_key`. Compare 3,04% no histórico com 0,48% no M1 ponderado.
   Explique a diferença entre tempo de calendário e qualquer compra futura.
4. **Logística.** Compare notas de atraso por UF e imponha um patamar mínimo
   de entregas por grupo. Discuta efeitos de seleção, fabricante e mistura
   regional antes de interpretar a diferença.
5. **Previsão.** Rode o segundo notebook e reproduza a tabela de teste final.
   Explique por que o baseline foi melhor fora da seleção e por que a
   decisão retrospectiva deve preservar o modelo selecionado antes do teste.

Para entrevista, use o teste de múltiplos itens e pagamentos do mesmo pedido
como exemplo concreto de fan-out. Mostre que a segunda carga preservou
as assinaturas das tabelas Gold. Compare as duas etapas da avaliação
preditiva em tabelas separadas. [Código da auditoria](../scripts/audit_olist.py) · [Descobertas](../reports/REAL_DATA_FINDINGS.md)
