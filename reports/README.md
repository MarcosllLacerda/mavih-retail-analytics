# Resultados reproduzíveis

Os resultados históricos estão em [REAL_DATA_FINDINGS.md](REAL_DATA_FINDINGS.md).
O comando `.venv/bin/python scripts/audit_olist.py` reconcilia o warehouse e
grava o relatório estruturado em `data/processed/olist-audit.json`.
A [metodologia](../docs/METHODOLOGY.md) descreve as definições e a
[documentação de validação](../VALIDATION.md) registra as execuções.

`MAVIH_DB=data/processed/olist.duckdb .venv/bin/python scripts/run_notebooks.py`
grava os notebooks executados em `data/processed/notebooks/`. Use
`sh scripts/train.sh --target units` ou `--target revenue` para obter os erros
e as projeções no formato JSON. O relatório nativo de Power BI depende do
[procedimento de importação](../dashboards/POWER_BI.md).
