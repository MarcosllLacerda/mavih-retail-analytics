# 02 · Python

`generate_demo` usa um gerador `Random(SEED)` local e grava CSVs com
`csv.writer`. Repetir a função com a mesma semente e número de semanas
reproduz os arquivos. Evite o estado global quando um teste precisa controlar
a aleatoriedade. [Gerador](../mavih/sources.py)

A função `build` usa gerenciadores de contexto para fechar DuckDB e eliminar
arquivos temporários. O destino anterior continua disponível se uma etapa
falhar. Modifique a fixture em testes para montar um CSV incompleto e observe
a exceção de esquema. [Pipeline](../mavih/pipeline.py)
