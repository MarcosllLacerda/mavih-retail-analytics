# Fontes e proveniência

| Contexto | Origem | Período |
|---|---|---|
| Retail Analytics — Olist | Brazilian E-Commerce Public Dataset by Olist, nove CSVs entregues pelo usuário em dois ZIPs | Compra observada de 04/09/2016 a 17/10/2018 |
| Retail Analytics — demonstração | Gerador determinístico, semente 42 | 02/01/2023 a 29/12/2024 |
| Business Simulation — Mavih | Operação sintética de custos e estoque, semente 43 | 01/01/2025 a 31/03/2025 |

O catálogo do Kaggle atribui o dataset ao Olist sob **CC BY-NC-SA 4.0**.
Confira os termos na origem antes de redistribuir ou reutilizar os dados.
A licença exige atribuição, restringe uso comercial e impõe a mesma licença
a adaptações redistribuídas. Tabelas e capturas com resultados Olist incluem
a atribuição da fonte e seguem CC BY-NC-SA 4.0 quando aplicável. MIT cobre o código. ZIPs, CSVs de origem,
exportações e bancos locais ficam fora do Git. O download nesta instância
retornou 403. A execução usou as cópias entregues diretamente. [Catálogo Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)

## Integridade dos arquivos recebidos

| Arquivo | Bytes | SHA-256 |
|---|---:|---|
| `archive_parte_1.zip` | 22.869.466 | `90151965e10e9df2d297486861c6f8befb169aeb9d3f32da69056399addd4dfb` |
| `archive_parte_2.zip` | 21.502.994 | `70193b4f6e33806a1de1f522154d44b9259252c3a588d3a0c7bcee954f519121` |

Os dois ZIPs são independentes. Os hashes identificam os anexos recebidos,
sem comparação com um checksum oficial do ZIP original. O importador registra
os hashes dos CSVs em `data/raw/olist/.mavih-olist.json`. O warehouse grava
metadados de entrada em `meta.olist_source` e `meta.quality`.

## Reprodução

1. Obtenha legalmente o arquivo pela ficha oficial. Faça login no Kaggle se necessário.
2. Importe o ZIP ou os dois ZIPs complementares. O importador também aceita um diretório com os nove CSVs extraídos.
3. Construa o warehouse e gere o relatório agregado.

```sh
sh scripts/acquire_olist.sh /caminho/brazilian-ecommerce.zip
# Alternativa para os dois anexos recebidos:
sh scripts/acquire_olist.sh /caminho/archive_parte_1.zip /caminho/archive_parte_2.zip
sh scripts/process.sh build
.venv/bin/python scripts/audit_olist.py
```

O importador exige `olist_customers_dataset.csv`, `olist_geolocation_dataset.csv`,
`olist_order_items_dataset.csv`, `olist_order_payments_dataset.csv`,
`olist_order_reviews_dataset.csv`, `olist_orders_dataset.csv`,
`olist_products_dataset.csv`, `olist_sellers_dataset.csv` e
`product_category_name_translation.csv`. A leitura até EOF verifica o CRC de
cada CSV selecionado. Os cabeçalhos são verificados antes da publicação.
Campos como comentários livres de avaliações ficam na Bronze e não fazem parte
do contrato tipado da Gold. [Dicionário](docs/DATA_DICTIONARY.md)
