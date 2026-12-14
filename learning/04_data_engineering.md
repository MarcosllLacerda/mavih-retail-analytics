# 04 · Engenharia de dados

Em `stage`, o CSV entra em Bronze como texto. Silver aplica `try_cast`,
valida campos obrigatórios e escolhe uma linha por chave com `row_number`.
Colunas opcionais permanecem vazias; registros descartados são contabilizados.
Gold usa joins para limitar fatos a chaves válidas.

Reconcilie `raw_rows = invalid_rows + duplicate_rows + silver_rows`. Calcule a
diferença de Silver para Gold em `orphan_rows`. O SHA-256 permite distinguir
alterações reais de entrada de mudanças de processamento. [Pipeline](../mavih/pipeline.py)
