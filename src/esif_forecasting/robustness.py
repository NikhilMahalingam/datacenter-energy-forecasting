"""Score operational diagnostics and check selection sensitivity without refitting."""

import numpy as np
import pandas as pd

from .bootstrap import RESULTS, calendar_draws, paired_forecasts
from .extensions import OUTPUT

MODELS = ["persistence", "ridge", "autoregression", "rolling_ridge",
          "level_boost", "residual_boost"]
BLOCK = 7
DRAWS = 10_000


def periods(data):
    for (year, horizon), group in data.groupby([data.target_start.dt.year, "horizon_hours"]):
        days = pd.date_range(f"{year}-01-01", f"{year}-07-31")
        yield year, horizon, days, group.set_index("target_start").sort_index()


def losses(data, models):
    errors = data[models].rsub(data.actual_kw, axis=0)
    shortfall = errors.clip(lower=0)
    return {"mae": errors.abs(), "shortfall": shortfall,
            "double_shortfall_cost": errors.abs() + shortfall}


def summarize(values, mask, days, rng):
    # Keep empty dates on the calendar, even for rare subsets. Resample the count too.
    selected = values.loc[mask]
    totals = selected.assign(count=1).reindex(values.index, fill_value=0)
    draws = calendar_draws(totals, days, BLOCK, DRAWS, rng)
    valid = draws[draws["count"] > 0]
    averages = valid.div(valid["count"], axis=0)
    reference = values.columns[0]
    for name in values:
        delta = selected[name] - selected[reference]
        low, high = np.quantile(averages[name] - averages[reference], [.025, .975])
        yield dict(model=name, n=len(selected), mean=selected[name].mean(), reference=reference,
                   difference=delta.mean(), lower=low, upper=high, valid_draws=len(valid))


def diagnostics(data, days, rng):
    subsets = {"all": data.actual_kw.notna(),
               "high_actual": data.actual_kw >= data.actual_kw.quantile(.9),
               "high_issue": data.persistence >= data.persistence.quantile(.9)}
    for metric, values in losses(data, MODELS).items():
        for subset, mask in subsets.items():
            for row in summarize(values, mask, days, rng):
                yield dict(metric=metric, subset=subset, **row)

    common = data.dropna(subset=["stale_ridge", "stale_persistence"])
    for names in [["persistence", "ridge", "stale_persistence", "stale_ridge"],
                  ["stale_persistence", "stale_ridge"], ["ridge", "stale_ridge"],
                  ["ridge", "rolling_ridge", "autoregression", "residual_boost"],
                  ["level_boost", "residual_boost"]]:
        group = common if any(n.startswith("stale") for n in names) else data
        values = losses(group, names)["mae"]
        for row in summarize(values, group.actual_kw.notna(), days, rng):
            yield dict(metric="mae", subset="paired", **row)


def leave_month_out(data):
    errors = losses(data, MODELS)["mae"]
    for month in range(1, 8):
        retained = errors.loc[errors.index.month != month]
        for name in MODELS:
            yield dict(excluded=month, model=name, n=len(retained), mae=retained[name].mean(),
                       difference=(retained[name] - retained.persistence).mean())


def adjusted_intervals(rng):
    original = paired_forecasts(RESULTS / "2025/fixed", RESULTS / "2025/monthly")
    for year, horizon, days, data in periods(original):
        models = [column for column in data if "__" in column]
        assert len(models) == 8
        loss = losses(data, ["persistence", *models])["mae"]
        delta = loss[models].sub(loss.persistence, axis=0)
        draws = calendar_draws(delta, days, BLOCK, 100_000, rng)
        tail = .025 / (2 * len(models))
        for name in models:
            low, high = draws[name].quantile([tail, 1 - tail])
            yield dict(year=year, horizon=horizon, model=name, difference=delta[name].mean(),
                       lower=low, upper=high)


def main():
    dataset = pd.read_csv(OUTPUT / "predictions.csv", parse_dates=["target_start"])
    rng = np.random.default_rng(42)
    scores, omissions, deciles = [], [], []
    for year, horizon, days, data in periods(dataset):
        key = dict(year=year, horizon=horizon)
        scores.extend({**key, **row} for row in diagnostics(data, days, rng))
        omissions.extend({**key, **row} for row in leave_month_out(data))
        for signal in ["actual_kw", "persistence"]:
            bins = pd.qcut(data[signal], 10, labels=False)
            for decile, group in data.groupby(bins):
                mae = losses(group, MODELS)["mae"].mean()
                deciles.append(dict(**key, signal=signal, decile=decile + 1, n=len(group),
                                    minimum=group[signal].min(), **mae))
    for name, rows in [("diagnostics", scores), ("omissions", omissions),
                       ("deciles", deciles), ("adjusted", adjusted_intervals(np.random.default_rng(42)))]:
        pd.DataFrame(rows).to_csv(OUTPUT / f"{name}.csv", index=False)


if __name__ == "__main__":
    main()
