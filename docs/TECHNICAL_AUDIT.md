# Auditoria técnica da integração Olist

| Gravidade | Achado | Correção e evidência |
|---|---|---|
| Alta | O primeiro anexo excedia o limite de 32 MiB. O importador esperava um ZIP com sete arquivos. | Recebidos dois ZIPs independentes. O importador valida os nove nomes, tamanho, duplicidade, CRC, cabeçalhos e SHA-256 antes da publicação dos CSVs. O warehouse rejeita CSVs com hash diferente do manifesto. |
| Alta | Forecasting comparava modelos apenas nas janelas usadas para selecioná-los. | As últimas quatro semanas completas foram isoladas. Testes alteram o holdout e conferem que a escolha e os resíduos de desenvolvimento permanecem iguais. Na base real, o teste reservou 30/07 a 26/08/2018 e favoreceu o ingênuo. |
| Alta | Um JOIN ingênuo de itens e pagamentos multiplicaria valores quando ambos tivessem várias linhas por pedido. | O cálculo executivo permanece em grãos independentes. A consulta de reconciliação agrega cada fato antes do JOIN. A fixture matemática e o teste Olist conferem pedidos, clientes, itens, produtos, frete e valor pago. |
| Média | A série mensal contava apenas pedidos com itens, enquanto o total executivo incluía todos os comerciais. | O agregado temporal usa o mesmo grão e regra de pedidos do executivo. A comparação real revalida as somas das séries. |
| Média | O filtro de categoria cortava a cesta antes de calcular as regras, eliminando os pares de outras categorias. | O filtro restringe as regras exibidas após o cálculo sobre as cestas completas de data e UF. O teste compara os denominadores com e sem categoria. |
| Média | As duas fontes de interface compartilham arquitetura e o selo do varejo aparecia também na simulação. | Páginas de estoques e finanças exibem Business Simulation — Mavih e origem sintética. Olist tem prioridade ao iniciar quando o warehouse existe. A exportação inclui origem por linha. |
| Média | Coordenadas não têm chave única por prefixo de CEP. Juntar observações geográficas a itens causaria fan-out. | Exatos 261.831 registros repetidos foram removidos em Silver. A dimensão geográfica agrega coordenadas válidas por prefixo e UF. As métricas regionais mantêm a UF do fato. |
| Média | K-Means treinava e avaliava várias soluções a cada consulta sobre toda a população. | Ajuste determinístico em até 10.000 clientes com comparação interna em amostra comum de até 2.000. Atribuição de rótulos a todos os elegíveis. O desempenho é medido no ambiente local. |
| Média | As pontas de 2016 e de setembro/outubro de 2018 têm registros esparsos. | Previsão padrão da fonte real usa janeiro de 2017 a agosto de 2018 e semanas completas; filtros explícitos de data permitem outros recortes. As projeções estão identificadas como retrospectivas. |

## Evidências e limites

- Esta execução registrou zero órfãos nos fatos e 7.356 campos ausentes nas
  colunas tipadas. Datas opcionais e campos de produto concentram ausências.
  Os comentários livres de avaliações permanecem na Bronze.
- As duas cargas reproduziram contagens e assinaturas de 12 tabelas Gold,
  hashes de entrada, qualidade e totais de reconciliação. A assinatura utiliza
  o hash do DuckDB e destina-se a comparar execuções na mesma versão.
- Os números e as interpretações vêm do warehouse real. Margens permanecem
  restritas ao caso sintético. Geolocalização, atraso e meios de pagamento
  representam registros observados no dataset.
- O Power BI Desktop é necessário para confirmar a execução das medidas
  e do relatório nativo. O CSV, a modelagem e as consultas foram verificados.
  O arquivo oficial anterior ao fracionamento segue indisponível. Os hashes
  descrevem os dois ZIPs recebidos e os CSVs extraídos.

[Validação](../VALIDATION.md) · [Descobertas reais](../reports/REAL_DATA_FINDINGS.md)
