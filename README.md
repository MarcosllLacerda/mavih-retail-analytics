# Mavih Retail Analytics

Projeto de Data Analytics e Business Intelligence sobre vendas, clientes e
entregas do marketplace Olist. O warehouse local preserva o grão dos fatos,
audita a qualidade e alimenta as análises, a API FastAPI e o dashboard React.

![Visão executiva calculada sobre a base real do Olist](docs/olist-executivo.png)

A integração processou **1.550.922 linhas de origem** em nove CSVs.
O recorte comercial tem **98.207 pedidos**, **94.990 clientes** e
**R$ 13.494.400,74 em receita de produtos**. As simulações de estoque, custos,
preços e margens usam a operação sintética Mavih, identificada no app.
[Resultados reais](reports/REAL_DATA_FINDINGS.md) · [Estudo de caso](docs/PORTFOLIO_CASE_STUDY.md)

## Execução local

Na raiz, com Python 3.11+ e Node.js 22+:

```sh
sh scripts/install.sh
sh scripts/acquire_olist.sh /caminho/brazilian-ecommerce.zip
sh scripts/process.sh build
sh scripts/start.sh
```

O app usa a porta local 3000. A documentação OpenAPI fica em `/docs`.
Use `MAVIH_HOST=0.0.0.0` quando precisar disponibilizar o serviço fora
do loopback e `PORT` para escolher a porta. A API usa o perfil Olist quando
`data/processed/olist.duckdb` existe. Para reproduzir a demonstração, execute
`sh scripts/process.sh demo` e inicie com
`MAVIH_DB=data/processed/mavih.duckdb sh scripts/start.sh`.
[Origem, licença e ingestão dos dois anexos](DATA_SOURCES.md)

## Reprodução das análises

```sh
.venv/bin/python scripts/audit_olist.py
MAVIH_DB=data/processed/olist.duckdb .venv/bin/python scripts/run_notebooks.py
.venv/bin/python -m mavih.cli export-bi --output data/processed/power-bi/olist
MAVIH_REAL_TEST_DB=data/processed/olist.duckdb .venv/bin/pytest -q
.venv/bin/ruff check .
npm --prefix frontend run build
```

Para comparar duas cargas independentes:

```sh
MAVIH_DB=data/processed/olist-repeat.duckdb sh scripts/process.sh build
.venv/bin/python scripts/audit_olist.py --db data/processed/olist-repeat.duckdb \
  --compare data/processed/olist-audit.json --output data/processed/olist-repeat-audit.json
```

Para os marts opcionais, crie o ambiente dbt e use o warehouse real:

```sh
python3 -m venv .venv-dbt
.venv-dbt/bin/pip install -r dbt/requirements.txt
MAVIH_DB=data/processed/olist.duckdb sh scripts/run_dbt.sh
```

Com o app real iniciado, instale o navegador de teste com
`npm --prefix frontend exec -- playwright install chromium` e execute
`MAVIH_TEST_SOURCE=olist npm --prefix frontend test`.

`docker compose up --build` inicia uma instância com volume local e gera
a demonstração quando não há warehouse. Para usar o warehouse real em um
contêiner, monte o arquivo DuckDB em modo de leitura e aponte `MAVIH_DB`
para seu caminho dentro do contêiner. Em ambiente com proxy TLS, o build aceita
a CA pelo segredo BuildKit `proxy_ca`. [Validação do ambiente](VALIDATION.md)

## Documentação

- [Arquitetura](ARCHITECTURE.md) · [Dicionário](docs/DATA_DICTIONARY.md) · [Metodologia](docs/METHODOLOGY.md)
- [Auditoria técnica](docs/TECHNICAL_AUDIT.md) · [Power BI](dashboards/POWER_BI.md)
- [Trilha de aprendizado](learning/16_project_walkthrough.md) · [Exercícios com Olist](learning/17_olist_real.md)
- [Estado da implementação](TASKS.md) · [Licença do código](LICENSE)
