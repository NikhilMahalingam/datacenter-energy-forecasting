"""Exploratory monthly forecasts on the original January-July evaluation rows."""

from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from threadpoolctl import threadpool_limits

from .evaluation import Fold, split
from .features import HOUR, forecast_table, historical_features
from .models import fit_predict

OUTPUT = Path("results/extensions")
KEYS = ["horizon_hours", "issue_time"]


def frames(hourly, horizon):
    groups = historical_features(hourly)
    features = groups["power"].join(groups["weather"])
    labels = forecast_table(hourly, horizon).drop(columns="seasonal_naive")
    prompt = labels.join(features).dropna()

    # Shift the measurements before making lags. Calendar and target times stay fixed.
    stale = historical_features(hourly.asfreq("h").shift(1))
    delayed = labels.assign(persistence=stale["power"].target_kw_lag0)
    delayed = delayed.join(stale["power"]).join(stale["weather"]).dropna()
    return prompt, delayed, list(features)


def monthly_fits(frame, delayed, columns, fold, config):
    gap = config["gap_hours"]
    train, test = split(frame, fold, gap)
    recent = train[train.target_end > test.index.min() - gap * HOUR - pd.Timedelta(days=90)]
    changes = train.assign(actual_kw=train.actual_kw - train.persistence)
    output = test[["target_start", "actual_kw", "persistence"]].copy()
    history = [c for c in columns if c.startswith("target_kw_")]
    stale_train, stale_test = split(delayed, fold, gap)
    output["stale_persistence"] = stale_test.persistence
    records = []
    for name, data, sample, predictors in [
        ("autoregression", train, test, history),
        ("rolling_ridge", recent, test, columns),
        ("residual_boost", changes, test, columns),
        ("stale_ridge", stale_train, stale_test, columns),
    ]:
        residual = name == "residual_boost"
        model = "hist_gradient_boosting" if residual else "ridge"
        grid = config["boosting_leaves" if residual else "ridge_alpha"]
        pred, info = fit_predict(model, grid, data, sample, predictors, config["seed"], gap)
        values = pd.Series(pred, index=sample.index)
        output[name] = values + sample.persistence if residual else values
        records.append(dict(model=name, fold=fold.name, rows=len(data),
                            first_label=data.target_end.min(), last_label=data.target_end.max(),
                            first_issue=sample.index.min(), selected=info["selected"]))
    return output, pd.DataFrame(records)


def forecasts(hourly, config):
    predictions, tuning = [], []
    for horizon in config["horizon_hours"]:
        prompt, delayed, columns = frames(hourly, horizon)
        for year in (2024, 2025):
            for start in pd.date_range(f"{year}-01-01", periods=7, freq="MS"):
                fold = Fold(str(start.to_period("M")), start, start + pd.offsets.MonthBegin())
                print(horizon, fold.name, flush=True)
                output, records = monthly_fits(prompt, delayed, columns, fold, config)
                predictions.append(output.assign(horizon_hours=horizon))
                tuning.append(records.assign(horizon_hours=horizon))
    return pd.concat(predictions).reset_index(), pd.concat(tuning, ignore_index=True)


def check_archive(predictions):
    archived = pd.concat([
        pd.read_csv(Path("results") / folder / "test_predictions.csv",
                    parse_dates=["issue_time", "target_start"])
        for folder in ("monthly", "2025/monthly")
    ])
    ref = archived[archived.target_start.dt.month <= 7].set_index(KEYS).sort_index()
    result = predictions.set_index(KEYS).sort_index()
    pd.testing.assert_index_equal(result.index, ref.index)
    for name in ["persistence", "actual_kw"]:
        np.testing.assert_allclose(result[name], ref[name], rtol=1e-10)
    result["ridge"] = ref.ridge__power_weather
    result["level_boost"] = ref.hist_gradient_boosting__power_weather
    return result.reset_index()


def main():
    config = yaml.safe_load(Path("configs/monthly.yaml").read_text())
    hourly = pd.read_parquet(Path(config["processed_dir"]) / "hourly.parquet")
    with threadpool_limits(limits=1):
        predictions, tuning = forecasts(hourly, config)
    checked = check_archive(predictions)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    checked.to_csv(OUTPUT / "predictions.csv", index=False)
    tuning.to_csv(OUTPUT / "fits.csv", index=False)


if __name__ == "__main__":
    main()
