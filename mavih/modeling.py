"""Interpretable customer scoring and chronological demand backtesting."""

from datetime import date, timedelta

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from mavih.analytics import customer_rows, rows


def segmentation(db, scope, clusters=True):
    customers = customer_rows(db, scope)
    if not customers:
        return dict(summary=[], customers=[], clustering=None)
    matrix = np.array([[max(0, r["recency"]), r["frequency"], float(r["monetary"])] for r in customers])
    boundaries = np.quantile(matrix, [0.2, 0.4, 0.6, 0.8], axis=0)
    scores = np.column_stack(
        [np.searchsorted(boundaries[:, column], matrix[:, column], side="left") + 1 for column in range(3)]
    )
    scores[:, 0] = 6 - scores[:, 0]
    summary = {}
    for customer, (r, f, m) in zip(customers, scores, strict=True):
        if customer["frequency"] == 1:
            segment = "Compra única"
        elif r >= 4 and f >= 4 and m >= 4:
            segment = "Campeões"
        elif r <= 2:
            segment = "Em risco"
        else:
            segment = "Recorrentes"
        customer.update(segment=segment, r=int(r), f=int(f), m=int(m))
        group = summary.setdefault(segment, dict(segment=segment, customers=0, revenue=0))
        group["customers"] += 1
        group["revenue"] += customer["monetary"]
    clustering = None
    if clusters and 15 <= len(customers) and len(np.unique(matrix, axis=0)) >= 4:
        scaled = StandardScaler().fit_transform(np.log1p(matrix))
        generator = np.random.default_rng(42)
        selection = generator.choice(len(scaled), size=min(len(scaled), 10_000), replace=False)
        fitting = scaled[selection]
        evaluation_size = min(len(fitting), 2000)
        # Use one shared sample across candidates so the scores are comparable.
        evaluation_sample = fitting[:evaluation_size]
        with threadpool_limits(limits=1):
            evaluation = []
            for k in (2, 3, 4):
                if len(np.unique(fitting, axis=0)) < k:
                    break
                fitted = KMeans(n_clusters=k, n_init=10, random_state=42).fit(fitting)
                sample_labels = fitted.predict(evaluation_sample)
                if len(set(sample_labels)) == k:
                    score = silhouette_score(evaluation_sample, sample_labels)
                    evaluation.append((float(score), k, fitted))
        if evaluation:
            score, k, fitted = max(evaluation, key=lambda candidate: (candidate[0], -candidate[1]))
            with threadpool_limits(limits=1):
                labels = fitted.predict(scaled)
            for customer, cluster in zip(customers, labels, strict=True):
                customer["cluster"] = int(cluster) + 1
            clustering = dict(
                k=k,
                silhouette=score,
                fit_size=len(fitting),
                evaluation_size=evaluation_size,
                scores=[dict(k=k, silhouette=s) for s, k, _ in evaluation],
            )
    return dict(
        summary=sorted(summary.values(), key=lambda group: -group["customers"]),
        customers=customers,
        clustering=clustering,
    )


def predict(values, model, horizon):
    if model == "Naive":
        return np.full(horizon, values[-1])
    if model == "Seasonal Naive":
        return np.resize(values[-52:], horizon)
    if model == "Moving Average":
        return np.full(horizon, np.mean(values[-4:]))
    level = values[0]
    for actual in values[1:]:
        level = 0.35 * actual + 0.65 * level
    return np.full(horizon, level)


def measure_errors(actual, predictions):
    errors = actual - predictions
    total = np.abs(actual).sum()
    return dict(
        mae=float(np.abs(errors).mean()),
        rmse=float(np.sqrt(np.mean(errors**2))),
        wape=float(np.abs(errors).sum() / total) if total else None,
    )


def evaluate_forecast(values, horizon):
    """Select within development data, then evaluate a frozen choice on the final window."""
    development, test = values[:-horizon], values[-horizon:]
    models = ["Naive", "Moving Average", "Exponential Smoothing"]
    minimum_training = 8
    if len(development) >= 52 + 2 * horizon:
        models.append("Seasonal Naive")
        minimum_training = 52
    calibration_start = max(minimum_training, len(development) - 8 * horizon)
    origins = range(calibration_start, len(development) - horizon + 1, horizon)
    actual = np.vstack([development[origin : origin + horizon] for origin in origins])
    metrics, residuals = [], {}
    for model in models:
        predictions = np.vstack([predict(development[:origin], model, horizon) for origin in origins])
        residuals[model] = actual - predictions
        metrics.append(dict(model=model, folds=len(actual), **measure_errors(actual, predictions)))
    metrics.sort(key=lambda result: (result["mae"], result["rmse"], models.index(result["model"])))
    winner = metrics[0]["model"]
    comparison = [
        dict(
            model=model,
            selected=model == winner,
            **measure_errors(test, predict(development, model, horizon)),
        )
        for model in dict.fromkeys((winner, "Naive"))
    ]
    return winner, metrics, comparison, residuals[winner]


def forecast(db, scope, horizon=4, target="units"):
    source = db.execute("SELECT source FROM meta.run").fetchone()[0]
    if source == "olist" and scope.start is None and scope.end is None:
        # The supplied extract has sparse edge months. Keep the audited comparison window explicit.
        scope = scope.model_copy(update={"start": date(2017, 1, 1), "end": date(2018, 8, 31)})
    bounds = rows(db, "SELECT min(date_key) AS lo, max(date_key) AS hi FROM gold.dim_date")[0]
    start, end = max(scope.start or bounds["lo"], bounds["lo"]), min(scope.end or bounds["hi"], bounds["hi"])
    if (end - start).days < 6:
        return dict(
            history=[],
            horizon=horizon,
            target=target,
            projections=[],
            metrics=[],
            model=None,
            holdout=[],
            holdout_start=None,
            holdout_end=None,
        )
    first = start + timedelta(days=(7 - start.weekday()) % 7)
    last = end - timedelta(days=(end.weekday() - 6) % 7 + 6)
    demand = rows(
        db,
        """
        SELECT date_trunc('week', purchase_date)::DATE AS week, count(*) AS units, sum(price) AS revenue
        FROM sales GROUP BY 1 ORDER BY 1""",
        scope=scope,
    )
    observed = {r["week"]: r for r in demand}
    weeks = [first + timedelta(weeks=i) for i in range((last - first).days // 7 + 1)]
    history = [
        dict(
            week=week,
            units=observed.get(week, {}).get("units", 0),
            revenue=observed.get(week, {}).get("revenue", 0),
        )
        for week in weeks
    ]
    values = np.array([r[target] for r in history], dtype=float)
    answer = dict(
        history=history,
        horizon=horizon,
        target=target,
        projections=[],
        metrics=[],
        model=None,
        holdout=[],
        holdout_start=None,
        holdout_end=None,
    )
    if len(values) < 12 + 3 * horizon or not values[:-horizon].any():
        return answer
    winner, metrics, holdout, errors = evaluate_forecast(values, horizon)
    predicted = predict(values, winner, horizon)
    # A descriptive range of past errors, published only with sufficient validation windows.
    band = np.quantile(errors, [0.1, 0.9], axis=0) if len(errors) >= 6 else None
    recent = float(np.mean(values[-8:]))
    earlier = float(np.mean(values[-16:-8]))
    answer.update(
        metrics=metrics,
        holdout=holdout,
        holdout_start=weeks[-horizon],
        holdout_end=weeks[-1] + timedelta(days=6),
        model=winner,
        trend=recent / earlier - 1 if earlier else None,
        projections=[
            dict(
                week=last + timedelta(weeks=i + 1),
                **{target: float(value)},
                lower=max(0.0, float(value + band[0, i])) if band is not None else None,
                upper=max(0.0, float(value + band[1, i])) if band is not None else None,
            )
            for i, value in enumerate(predicted)
        ],
    )
    return answer
