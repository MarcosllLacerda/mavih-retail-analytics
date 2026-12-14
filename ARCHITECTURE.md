# Arquitetura

```mermaid
flowchart LR
    O[ZIP Olist] --> B[Bronze: CSV original e tabela]
    D[Gerador de demonstração] --> B
    B --> S[Silver: tipos, chaves e regras]
    B --> Q[Relatório de qualidade]
    S --> Q
    S --> G[Gold: fatos e dimensões]
    G --> Q
    C[Gerador de operações] --> SIM[Schema simulation]
    G --> A[FastAPI]
    SIM --> A
    Q --> A
    A --> React
    G --> DBT[dbt: mart BI opcional]
    G --> N[Jupyter e SQL]
    G --> CSV[CSV do Power BI]
    SIM --> CSV
```

Cada banco comercial contém um perfil. A preparação cria um banco temporário
no diretório de destino, valida as chaves e reconcilia preço e quantidade antes
de substituir o arquivo. Reinicie a API após atualizar o banco selecionado.
Pedidos, itens, pagamentos e avaliações conservam granularidades separadas.
As regras e perdas por tabela ficam em `meta.quality`, com SHA-256 do CSV,
linhas recebidas, inválidas, duplicadas, tratadas, órfãs e contagem de células
sem valor após conversão. Os logs registram as mesmas contagens por execução.

As dimensões de cliente, produto, vendedor, data, categoria, localização e
pagamento são compatíveis com um modelo estrela. `gold.sales_items` resolve
atributos do pedido para os itens. `gold.order_service` agrega avaliações no
grão do pedido antes de associá-las aos prazos. O catálogo de simulação fica
no schema `simulation` e não tem FK para o histórico comercial.

O frontend React/TypeScript usa Recharts e consome FastAPI por HTTP. FastAPI
serve o bundle na mesma origem e oferece OpenAPI em `/docs`. O dbt materializa
dois marts opcionais sobre uma cópia local do warehouse, preservando o arquivo
que a API usa. [Dicionário](docs/DATA_DICTIONARY.md)

A integração Olist utiliza nove fontes. Os arquivos de tradução e
geolocalização enriquecem a dimensão de categoria e a área postal. A
dimensão postal é agregada por CEP prefixo e UF, com estatísticas de
correspondência em `meta.geo_coverage`. O manifesto vincula ZIPs e CSVs
ao warehouse. `meta.column_quality` distingue campo vazio e conversão
inválida. A interface identifica Retail Analytics e Business Simulation
em navegação e exportações. [Auditoria técnica](docs/TECHNICAL_AUDIT.md)
