# Decisões técnicas

- DuckDB armazena as três camadas em um arquivo local. SQL versionado materializa o
  modelo e evita a necessidade de um serviço de banco para a execução individual.
- A publicação do arquivo analítico é atômica. Cada carga constrói um banco
  temporário e valida chaves e valores antes de substituir o destino.
- A interface é independente do perfil de dados. A API fornece procedência e
  aplica os mesmos filtros nas consultas e nas exportações.
- O contrato comum permite reproduzir a demonstração e alternar para o ZIP
  oficial sem alterar a API. Os bancos são selecionados por `MAVIH_DB`. Um
  marcador nos arquivos da demonstração evita rotulá-los como Olist por engano.
- Recharts fornece gráficos responsivos em React com dados da API e formatação
  em português. O frontend tem a mesma origem da API na execução padrão.
- RFM explica os segmentos no dashboard. K-Means complementa a leitura com
  silhouette e backtesting cronológico compara modelos de previsão simples
  antes de justificar modelos com mais parâmetros.
- dbt constrói marts de BI a partir de Gold num arquivo separado. A carga
  transacional e seus controles de qualidade permanecem no pipeline Python.
- A ingestão Olist aceita um ZIP oficial, ZIPs independentes complementares ou
  os nove CSVs em um diretório. A carga compara SHA-256 com o manifesto para
  vincular os fatos ao conjunto efetivamente importado.
- A visão de pagamentos permanece no grão pedido após agregação dos seus
  registros. As medidas de item e frete são calculadas independentemente.
- A dimensão geográfica usa CEP prefixo e UF, com medianas de coordenadas.
  As medidas regionais continuam vinculadas à UF da compra.
- O forecast padrão exclui pontas esparsas do extrato Olist. Validação móvel
  usa desenvolvimento e teste final separado. A projeção retrospectiva
  reajusta o vencedor no recorte observado.
- K-Means usa amostragem determinística por orçamento de execução e silhouette
  num subconjunto comum. A comparação é descritiva e complementa RFM.
