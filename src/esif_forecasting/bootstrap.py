"""Paired calendar-block inference for the fixed and expanding ESIF forecasts."""

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .evaluation import scores
from .features import BASELINES
from .plots import plt, save

RESULTS = Path("results")
OUTPUT = RESULTS / "validation"
KEYS = ["horizon_hours", "issue_time", "target_start", "target_end"]
PERIODS = {
    "2024_Jan_Jul": ("2024-01-01", "2024-08-01"),
    "2025_Jan_Jul": ("2025-01-01", "2025-08-01"),
    "2024_full": ("2024-01-01", "2025-01-01"),
}


def paired_forecasts(fixed: Path, monthly: Path) -> pd.DataFrame:
    frames = []
    for directory in (fixed, monthly):
        frame = pd.read_csv(directory / "test_predictions.csv", parse_dates=KEYS[1:])
        if frame.duplicated(["horizon_hours", "issue_time"]).any():
            raise ValueError("Repeated forecast origin")
        frames.append(frame.set_index(KEYS).sort_index())
    common = ["actual_kw", *BASELINES]
    pd.testing.assert_frame_equal(frames[0][common], frames[1][common], check_exact=True)
    fitted = [column for column in frames[0] if "__" in column]
    combined = frames[0][common].join(frames[0][fitted].add_prefix("fixed_"))
    combined = combined.join(frames[1][fitted].add_prefix("monthly_"))
    if combined.isna().any().any():
        raise ValueError("Incomplete forecasts in matched sample")
    return combined.reset_index()


def calendar_draws(loss: pd.DataFrame, days: pd.DatetimeIndex, block: int,
                   replicates: int, rng: np.random.Generator) -> pd.DataFrame:
    """Draw the same days for all methods. Missing hours contribute neither loss nor count."""
    if not 1 <= block <= len(days):
        raise ValueError("Block length must fit the calendar")
    daily = loss.assign(hours=1).groupby(loss.index.normalize()).sum()
    totals = daily.reindex(days, fill_value=0).to_numpy()
    # Circular windows give each date equal inclusion probability at both boundaries.
    cumulative = np.vstack([np.zeros(totals.shape[1]), np.tile(totals, (2, 1)).cumsum(axis=0)])
    full, remainder = divmod(len(days), block)
    sampled = np.zeros((replicates, totals.shape[1]))
    for length in [block] * full + ([remainder] if remainder else []):
        starts = rng.integers(len(days), size=replicates)
        sampled += cumulative[starts + length] - cumulative[starts]
    if np.any(sampled[:, -1] == 0):
        raise ValueError("A bootstrap replicate contained no observed hours")
    return pd.DataFrame(sampled[:, :-1] / sampled[:, -1:], columns=loss.columns)


def contrasts(columns):
    for name in columns:
        if name != "persistence":
            yield name, "persistence"
        if name.startswith("monthly_"):
            yield name, name.replace("monthly_", "fixed_", 1)
        if name.endswith("__power_weather"):
            yield name, name.removesuffix("_weather")


def interval(period, horizon, block, first, second, point, draws, confidence):
    tail = (1 - confidence) / 2
    low, high = np.quantile(draws, [tail, 1 - tail])
    return dict(period=period, horizon_hours=horizon, block_days=block, first=first,
                second=second, difference_kw=point, lower_kw=low, upper_kw=high)


def analyze(records: dict, config: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(config["seed"])
    rows, intervals = [], []
    for horizon in (1, 24):
        losses = {}
        for period, (start, end) in PERIODS.items():
            data = records[start[:4]]
            test = data.loc[(data.horizon_hours == horizon) & (data.target_start >= start)
                            & (data.target_end <= end)].set_index("target_start")
            forecasts = test.drop(columns=["actual_kw", "issue_time", "horizon_hours", "target_end"])
            losses[period] = forecasts.sub(test.actual_kw, axis=0).abs()
            for name in forecasts:
                rows.append(dict(period=period, horizon_hours=horizon, model=name, n=len(test),
                                 **scores(test.actual_kw, forecasts[name], test.persistence)))
        for block in [config["primary_days"], *config["sensitivity_days"]]:
            samples = {}
            for period, loss in losses.items():
                days = pd.date_range(*PERIODS[period], freq="D", inclusive="left")
                draws = calendar_draws(loss, days, block, config["replicates"], rng)
                samples[period] = draws
                means = loss.mean()
                for first, second in contrasts(loss.columns):
                    intervals.append(interval(period, horizon, block, first, second,
                                              means[first] - means[second],
                                              draws[first] - draws[second], config["confidence"]))
            # Years have distinct observed hours. Pair models within years only.
            old, new = "2024_Jan_Jul", "2025_Jan_Jul"
            for model in losses[new]:
                intervals.append(interval("2025_minus_2024_Jan_Jul", horizon, block, model, model,
                                          losses[new][model].mean() - losses[old][model].mean(),
                                          samples[new][model] - samples[old][model],
                                          config["confidence"]))
    return pd.DataFrame(rows), pd.DataFrame(intervals)


def plot_intervals(table: pd.DataFrame, block: int) -> None:
    selected = table[(table.block_days == block) & (table.second == "persistence")]
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.6), layout="constrained", sharey=True)
    models = ["fixed_ridge__power_weather", "monthly_ridge__power_weather"]
    for axis, horizon in zip(axes, (1, 24)):
        axis.axvline(0, color="0.4", lw=1, ls="--")
        for year, offset, color in [(2024, -0.12, "#D55E00"), (2025, 0.12, "#0072B2")]:
            data = selected[(selected.period == f"{year}_Jan_Jul") &
                            (selected.horizon_hours == horizon)].set_index("first").loc[models]
            y = np.arange(2) + offset
            axis.hlines(y, data.lower_kw, data.upper_kw, color=color, lw=2)
            axis.scatter(data.difference_kw, y, color=color, label=str(year))
        axis.set(yticks=[0, 1], yticklabels=["Fixed Ridge", "Monthly Ridge"],
                 ylim=(-0.55, 1.55), title=f"{horizon} h", xlabel="MAE difference (kW)")
    axes[0].legend(ncols=2, loc="lower center", frameon=False)
    fig.suptitle("Weather-enabled Ridge minus persistence, January–July (95% intervals)")
    save(fig, OUTPUT / "ridge_intervals.png")


def main() -> None:
    config = yaml.safe_load(Path("configs/bootstrap.yaml").read_text())
    records = {"2024": paired_forecasts(RESULTS, RESULTS / "monthly"),
               "2025": paired_forecasts(RESULTS / "2025/fixed", RESULTS / "2025/monthly")}
    summary, intervals = analyze(records, config)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    summary.to_csv(OUTPUT / "period_metrics.csv", index=False)
    intervals.to_csv(OUTPUT / "mae_intervals.csv", index=False)
    plot_intervals(intervals, config["primary_days"])


if __name__ == "__main__":
    main()
