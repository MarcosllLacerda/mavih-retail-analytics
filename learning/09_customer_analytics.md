# 09 · Customer analytics

`customer_unique_id` representa o consumidor persistente. Contar
`customer_id` mede registros de endereços associados a compras. RFM mede a
distância da última compra, número de pedidos e valor no recorte. Tempo entre
compras compara datas via `lag` por consumidor.

K-Means trabalha com distâncias. `log1p` reduz a dispersão dos valores e o
escalonador evita que a receita domine pela unidade de medida. O silhouette
avalia coesão e separação internas. Para testar valor comercial, acompanhe
retenção ou resposta a uma oferta em uma janela posterior.
[Modelos](../mavih/modeling.py) · [Coortes](../sql/customers.sql)
