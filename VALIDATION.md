# Validação da integração Olist

Execução de 14/12/2026 no ambiente Linux, com Python 3.12, DuckDB 1.4.4,
Node.js 24 e Chromium headless. Os nove CSVs chegaram em dois ZIPs válidos.

| Verificação | Resultado observado |
|---|---|
| Aquisição | CRC confirmado pela leitura integral, 9 cabeçalhos validados e SHA-256 de cada ZIP/CSV registrado. |
| Bronze → Silver → Gold | 1.550.922 linhas Bronze, 1.289.091 Silver, 261.831 duplicatas de geolocalização tratadas, zero órfãos em fatos. |
| Reexecução independente | Mesmas contagens e assinaturas em 12 tabelas Gold. Mesmos hashes, indicadores e reconciliação. |
| `MAVIH_REAL_TEST_DB=data/processed/olist.duckdb .venv/bin/pytest -q` | 13 testes aprovados, incluindo integração Olist, critérios de cesta, teste de vazamento temporal e fixture financeira. |
| `.venv/bin/ruff check .` | Aprovado. |
| `npm --prefix frontend run build` | TypeScript e Vite concluídos. |
| `MAVIH_TEST_SOURCE=olist MAVIH_CHROMIUM=/usr/bin/chromium npm --prefix frontend test` | 4 testes aprovados com o warehouse real. Abrange filtros, CSV, paginação, simulação, contexto e navegação móvel. |
| `MAVIH_DB=data/processed/olist.duckdb .venv/bin/python scripts/run_notebooks.py` | 2 notebooks concluídos e salvos em `data/processed/notebooks/`. |
| dbt Core com cópia do Olist | 2 marts materializados e 7 testes aprovados. |
| Exportação Power BI | Fatos, dimensões e metadados reais exportados com `data_source=olist`, e tabelas sintéticas com `data_source=simulation`. |
| Docker | Build verificado com a CA do proxy. Inicialização demonstrativa e montagem do warehouse real verificadas por health, APIs e HTML. |

## Desempenho local

Medição sequencial com uma chamada de aquecimento e cinco requisições HTTP
locais por rota sobre o warehouse completo. Medianas observadas:
executivo 659 ms, executivo filtrado em SP 452 ms, produtos 169 ms,
clientes 212 ms, segmentação 1.238 ms, previsão 90 ms e exportação diária
115 ms. A segmentação foi a rota mais custosa. O ajuste tem amostra limitada,
e novos filtros recalculam o resultado. O ensaio mede navegação local e não
caracteriza concorrência ou SLA.

O TestClient emitiu aviso de depreciação do AnyIO. O Fontconfig sinalizou
falta de cache gravável enquanto os notebooks produziram as figuras.
O relatório nativo e as medidas DAX ainda precisam ser importados e
verificados no Power BI Desktop. [Auditoria e pendências](docs/TECHNICAL_AUDIT.md)
