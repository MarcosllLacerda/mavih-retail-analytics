# 10 · Forecasting

Execute `sh scripts/train.sh --horizon 4 --target units`. Cada origem aprende
com janelas anteriores e prevê as quatro semanas seguintes. Compare os
baselines sempre nas mesmas origens. Na avaliação exibida, a seleção usa
MAE e ainda precisa de um período independente para estimar generalização.

Naive usa o último realizado. Seasonal naive reutiliza a semana de um ano
antes. Média móvel reduz variação abrupta. Suavização exponencial pondera
mais as observações recentes. WAPE facilita a leitura relativa de erro de
demanda, desde que a soma observada seja positiva.
[Implementação](../mavih/modeling.py) · [Caso](../docs/PORTFOLIO_CASE_STUDY.md)
