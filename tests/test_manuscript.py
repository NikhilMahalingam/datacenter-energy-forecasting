"""Guard the published tables against stale values after a rerun."""

import re
from pathlib import Path

import pandas as pd

SOURCE = Path("paper/main.tex").read_text(encoding="utf-8")


def numbers(label):
    table = SOURCE.split(r"\label{tab:" + label + "}")[1].split(r"\end{table}")[0]
    return [float(x) for x in re.findall(r"[+-]?\d+\.\d{3}", table)]


def test_mae_tables():
    original = pd.read_csv("results/validation/period_metrics.csv")
    original = original[original.period.str.endswith("Jan_Jul")]
    extra = pd.read_csv("results/extensions/diagnostics.csv")
    extra = extra[(extra.metric == "mae") & (extra.subset == "all")]
    models = ["persistence", "seasonal_naive"] + [
        f"{schedule}_{method}__{features}"
        for method in ("ridge", "hist_gradient_boosting")
        for schedule in ("fixed", "monthly")
        for features in ("power", "power_weather")
    ]
    for table, data, keys, value, order in [
        ("mae", original, ["horizon_hours", "period"], "mae_kw", models),
        ("extra", extra, ["horizon", "year"], "mean",
         ["autoregression", "rolling_ridge", "residual_boost"]),
    ]:
        grid = data.pivot(index="model", columns=keys, values=value).sort_index(axis=1)
        assert numbers(table) == grid.loc[order].round(3).to_numpy().flatten().tolist()


def test_interval_table():
    intervals = pd.read_csv("results/validation/mae_intervals.csv")
    rows = intervals[(intervals.period == "2025_Jan_Jul") & (intervals.block_days == 7)
                     & (intervals["first"] == "monthly_ridge__power_weather")]
    ordered = rows.set_index("second").loc[
        ["persistence", "fixed_ridge__power_weather", "monthly_ridge__power"]]
    values = ordered[["difference_kw", "lower_kw", "upper_kw"]]
    assert numbers("diff") == values.round(3).to_numpy().flatten().tolist()


def test_references_in_order():
    cited = re.findall(r"\\cite\{([^}]+)\}", SOURCE)
    entries = re.findall(r"\\bibitem\{([^}]+)\}", SOURCE)
    assert list(dict.fromkeys(cited)) == entries
