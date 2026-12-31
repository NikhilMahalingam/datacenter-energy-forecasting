"""Compare the two 2024 protocols on identical targets and inspect the March transition."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .data import input_path
from .features import BASELINES, HOUR
from .plots import DISPLAY, mdates, plt, save

ROOT = Path("results")
MONTHLY = ROOT / "monthly"
OUTPUT = ROOT / "comparison"
KEYS = ["horizon_hours", "target_start", "target_end", "issue_time"]


def load_pair() -> tuple[pd.DataFrame, pd.DataFrame]:
    frames = []
    for directory in (ROOT, MONTHLY):
        data = pd.read_csv(directory / "test_predictions.csv", parse_dates=KEYS[1:])
        if data.duplicated(KEYS).any():
            raise ValueError("Duplicate forecast key")
        frames.append(data.set_index(KEYS).sort_index())
    fixed, monthly = frames
    # An inner join would silently drop origins when the two evaluations differ.
    columns = ["actual_kw", *BASELINES]
    pd.testing.assert_frame_equal(fixed[columns], monthly[columns], check_exact=True)
    january = monthly.fold.eq("2024-01")
    pd.testing.assert_frame_equal(fixed.loc[january, list(DISPLAY)],
                                  monthly.loc[january, list(DISPLAY)], atol=1e-10, rtol=0)
    return fixed.reset_index(), monthly.reset_index()


def comparisons(fixed: pd.DataFrame, monthly: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for horizon, group in monthly.groupby("horizon_hours"):
        for period, test in [("all", group), *group.groupby("fold")]:
            previous = fixed.loc[test.index]
            for name in DISPLAY:
                old = (previous[name] - test.actual_kw).abs().mean()
                new = (test[name] - test.actual_kw).abs().mean()
                rows.append(dict(horizon_hours=horizon, period=period, model=name, n=len(test),
                                 fixed_mae_kw=old, monthly_mae_kw=new, change_kw=new - old,
                                 reduction_pct=100 * (1 - new / old) if old else np.nan))
    return pd.DataFrame(rows)


def transition(hourly: pd.DataFrame, predictions: pd.DataFrame) -> None:
    # Use the source clock throughout. Hourly observations are indexed by period end.
    start = hourly.set_axis(hourly.index - HOUR)
    event = start.loc["2024-03-25":"2024-04-03"].copy()
    for horizon, group in predictions.groupby("horizon_hours"):
        event[f"scored_{horizon}h"] = event.index.isin(group.target_start)
    event.to_csv(OUTPUT / "transition_hours.csv", index_label="target_start")
    windows = {"before": ("2024-03-13", "2024-03-27"), "after": ("2024-03-29", "2024-04-12")}
    summaries = []
    for label, (left, right) in windows.items():
        window = start.loc[(start.index >= left) & (start.index < right)].dropna()
        summaries.append(dict(period=label, start=left, end_exclusive=right, n=len(window),
                              **window.median().to_dict()))
    pd.DataFrame(summaries).to_csv(OUTPUT / "window_medians.csv", index=False)

    power = pd.read_parquet(input_path(Path("data/raw"), "power", None),
                            columns=["ts", "hvac_kw", "it_power_kw", "pump_kw", "cooling_kw"])
    raw = power.set_index("ts").sort_index().loc["2024-03-27":"2024-03-29"]
    gaps = raw.index.to_series().diff()
    print("Longest power gap ends", gaps.idxmax(), "after", gaps.max())
    first = raw.loc["2024-03-28"].query("hvac_kw > 100").index[0]
    print("First crossing on March 28 and preceding record")
    print(raw.loc[:first].tail(2).to_string())

    fig, axes = plt.subplots(3, 1, sharex=True, figsize=(8, 5), layout="constrained")
    for ax, signal, label in zip(axes, ["hvac_kw", "it_power_kw", "temperature_c"],
                                 ["HVAC (kW)", "IT (kW)", "Outdoor (°C)"]):
        ax.plot(event.index, event[signal], color="#0072B2", lw=1.4)
        ax.axvline(first, color="#D55E00", ls="--", lw=1)
        ax.set_ylabel(label)
        ax.grid(axis="y", alpha=0.2)
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    axes[-1].set_xlabel("Hour start in 2024 (source clock)")
    axes[0].set_title("ESIF hourly measurements around the March 28 transition")
    save(fig, OUTPUT / "transition.png")


def comparison_plot(table: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(9, 5.7), layout="constrained", sharex=True)
    for row, horizon in enumerate((1, 24)):
        data = table.loc[(table.horizon_hours == horizon) & (table.period != "all")]
        for col, model in enumerate(("ridge", "hist_gradient_boosting")):
            ax = axes[row, col]
            values = data.loc[data.model == model + "__power_weather"]
            baseline = data.loc[data.model == "persistence"]
            x = np.arange(1, 13)
            ax.plot(x, baseline.fixed_mae_kw, color="0.25", ls=":", label="Persistence")
            ax.plot(x, values.fixed_mae_kw, color="#D55E00", ls="--", label="Fixed")
            ax.plot(x, values.monthly_mae_kw, color="#0072B2", marker="o", ms=3, label="Monthly")
            ax.set_title(f"{horizon} h · {['Ridge', 'Boosting'][col]} with weather")
            ax.set(xticks=x, ylabel="MAE (kW)", ylim=(0, None))
            ax.grid(axis="y", alpha=0.2)
    axes[0, 0].legend(fontsize=8)
    fig.supxlabel("Target month in 2024", fontsize=10)
    save(fig, OUTPUT / "retraining.png")


def main() -> None:
    metadata = [json.loads((folder / "run_metadata.json").read_text()) for folder in (ROOT, MONTHLY)]
    if metadata[0]["audit"] != metadata[1]["audit"]:
        raise ValueError("Input audits differ between protocols")
    fixed, monthly = load_pair()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    table = comparisons(fixed, monthly)
    table.to_csv(OUTPUT / "paired_mae.csv", index=False)
    transition(pd.read_parquet("data/processed/hourly.parquet"), monthly)
    comparison_plot(table)


if __name__ == "__main__":
    main()
