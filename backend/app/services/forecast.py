"""One example per exercise per session, in chronological order."""

from math import isfinite

MIN_HISTORY = 20


def forecast(history):
    n = len(history)
    result = {
        "sessions": n,
        "required": MIN_HISTORY,
        "method": "last session",
        "estimate": history[-1]["best"],
    }
    if n < MIN_HISTORY:
        return result
    import pandas as pd
    from sklearn.linear_model import Ridge
    from sklearn.metrics import mean_absolute_error, mean_squared_error
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    frame = pd.DataFrame(history, columns=["date", "best", "volume", "effort"])
    if frame.isna().any().any() or not all(
        isfinite(x) for x in frame[["best", "volume", "effort"]].to_numpy().flat
    ):
        return result
    frame["mean3"] = frame.best.rolling(3).mean()
    frame["change"] = frame.best.diff()
    frame["gap"] = frame.date.map(lambda day: day.toordinal()).diff()
    features = frame.drop(columns="date").iloc[2:]
    # Row t predicts t+1. Hold the most recent feature row for the live estimate.
    x = features.iloc[:-1]
    y = frame.change.iloc[3:]
    split = len(x) - max(5, len(x) // 4)
    model = make_pipeline(StandardScaler(), Ridge(alpha=5))
    model.fit(x.iloc[:split], y.iloc[:split])
    actual = frame.best.iloc[3:].iloc[split:]
    predicted = x.best.iloc[split:].to_numpy() + model.predict(x.iloc[split:])
    baseline = x.best.iloc[split:]
    mae = mean_absolute_error(actual, predicted)
    naive = mean_absolute_error(actual, baseline)
    result.update(
        mae=round(mae, 2),
        rmse=round(mean_squared_error(actual, predicted) ** 0.5, 2),
        baseline_mae=round(naive, 2),
        baseline_rmse=round(mean_squared_error(actual, baseline) ** 0.5, 2),
        test_size=len(actual),
    )
    if mae < naive:
        model.fit(x, y)
        value = history[-1]["best"] + float(model.predict(features.tail(1))[0])
        if isfinite(value) and round(value, 1) > 0:
            result.update(method="ridge regression", estimate=round(value, 1))
    return result
