from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from .features import HOUR

POWER_LABEL = "Mechanical/cooling-plant auxiliary power (kW)"
DISPLAY = {
    "persistence": "Persistence", "seasonal_naive": "Previous day",
    "ridge__power": "Ridge · power", "ridge__power_weather": "Ridge · power + weather",
    "hist_gradient_boosting__power": "Boosting · power",
    "hist_gradient_boosting__power_weather": "Boosting · power + weather",
}


def save(fig, path: Path) -> None:
    fig.savefig(path, dpi=300, bbox_inches="tight")
    # Stable IDs and no creation timestamp keep reruns comparable in Git.
    with matplotlib.rc_context({"svg.hashsalt": "esif", "svg.fonttype": "none"}):
        svg = path.with_suffix(".svg")
        fig.savefig(svg, dpi=300, bbox_inches="tight", metadata={"Date": None})
        lines = svg.read_text(encoding="utf-8").splitlines()
        svg.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf-8")
    plt.close(fig)


def representative_period(test: pd.DataFrame) -> pd.DataFrame:
    test = test.sort_values("target_start")
    breaks = test.target_start.diff().ne(HOUR) | test.fold.ne(test.fold.shift())
    stretches = list(test.groupby(breaks.cumsum(), sort=False))
    for _, group in stretches:
        if len(group) >= 168:
            return group.iloc[:168]
    return max(stretches, key=lambda item: len(item[1]))[1]


def forecast_trace(test: pd.DataFrame, horizon: int, directory: Path) -> dict:
    segment = representative_period(test)
    fig, axes = plt.subplots(2, 1, figsize=(8, 4.8), sharex=True, sharey=True, layout="constrained")
    for axis, models in zip(axes, (("persistence", "seasonal_naive"),
                                   ("ridge__power_weather", "hist_gradient_boosting__power_weather"))):
        axis.plot(segment.target_start, segment.actual_kw, color="0.15", label="Observed", lw=1.5)
        for model, color, style in zip(models, ("#0072B2", "#D55E00"), ("--", ":")):
            axis.plot(segment.target_start, segment[model], color=color,
                      linestyle=style, label=DISPLAY[model], lw=1.4)
        axis.legend(fontsize=8, ncols=3, loc="lower center", bbox_to_anchor=(0.5, 1), frameon=False)
    fig.suptitle(f"{horizon}-hour-ahead forecasts", fontsize=12)
    axes[-1].set_xlabel("Target hour start (source clock)")
    locator = mdates.AutoDateLocator(minticks=3, maxticks=7)
    axes[-1].xaxis.set_major_locator(locator)
    axes[-1].xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    fig.supylabel(POWER_LABEL, fontsize=10)
    save(fig, directory / f"forecast_{horizon}h.png")
    return {"start": str(segment.target_start.iloc[0]), "end": str(segment.target_end.iloc[-1]),
            "hours": len(segment), "fold": segment.fold.iloc[0]}


def skill_plot(metrics: pd.DataFrame, directory: Path) -> None:
    groups = list(metrics.groupby("horizon_hours"))
    fig, axes = plt.subplots(1, len(groups), figsize=(8, 3.5), sharey=True,
                             squeeze=False, layout="constrained")
    for ax, (horizon, frame) in zip(axes[0], groups):
        ax.axvline(0, color="0.6", lw=1)
        for i, column in enumerate(DISPLAY):
            model, _, feature_set = column.partition("__")
            values = frame.loc[(frame.model == model) & (frame.feature_set == (feature_set or "baseline"))]
            fold = values.loc[values.scope == "fold", "mae_skill"]
            pooled = values.loc[values.scope == "pooled", "mae_skill"]
            if len(fold) > 1:
                ax.scatter(fold, np.full(len(fold), i), color="0.55", s=18,
                           label="Fold" if i == 0 else None)
            ax.scatter(pooled, [i], color="#0072B2", marker="D", s=24, label="Pooled" if i == 0 else None)
            value = pooled.iloc[0]
            if len(fold) > 1 and pd.notna(value):
                ax.text(0.98, i, f"{value:.3f}", transform=ax.get_yaxis_transform(),
                        va="center", ha="right", fontsize=8)
            elif pd.notna(value):
                ax.annotate(f"{value:.3f}", (value, i), xytext=(7, 0), textcoords="offset points",
                            va="center", fontsize=8)
        ax.margins(x=0.35, y=0.1)
        ax.set_yticks(range(len(DISPLAY)), DISPLAY.values())
        ax.set_title(f"{horizon} h")
        ax.set_xlabel("MAE skill vs. persistence")
    axes[0, 0].invert_yaxis()
    if metrics.loc[metrics.scope == "fold", "fold"].nunique() > 1:
        axes[0, -1].legend(fontsize=8)
    save(fig, directory / "mae_skill.png")


def weather_ablation(metrics: pd.DataFrame, directory: Path) -> None:
    pooled = metrics.loc[(metrics.scope == "pooled") & (metrics.feature_set != "baseline")]
    table = pooled.pivot(index=["horizon_hours", "model"], columns="feature_set", values="mae_kw")
    fig, ax = plt.subplots(figsize=(7, 3.5), layout="constrained")
    positions = np.arange(len(table))
    ax.bar(positions - 0.18, table.power, width=0.36, color="#0072B2", label="Power history + time")
    ax.bar(positions + 0.18, table.power_weather, width=0.36, color="#E69F00", label="With weather")
    labels = {"ridge": "Ridge", "hist_gradient_boosting": "Boosting"}
    ax.set_xticks(positions, [f"{h} h · {labels[m]}" for h, m in table.index])
    ax.set_ylabel("Mean absolute error (kW)")
    for bars in ax.containers:
        ax.bar_label(bars, fmt="%.2f", fontsize=8, padding=3)
    ax.margins(y=0.15)
    ax.legend(ncols=2, loc="lower center", bbox_to_anchor=(0.5, 1), frameon=False)
    save(fig, directory / "weather_ablation.png")


def temperature_response(hourly: pd.DataFrame, directory: Path) -> None:
    data = hourly[["temperature_c", "target_kw"]].dropna()
    lower = 5 * np.floor(data.temperature_c / 5)
    bins = data.target_kw.groupby(lower.rename("lower_c")).agg(["count", "median", "mean"])
    bins.to_csv(directory / "temperature_bins.csv")
    fig, ax = plt.subplots(figsize=(6.4, 4), layout="constrained")
    ax.scatter(data.temperature_c, data.target_kw, alpha=0.12, s=5, color="#0072B2",
               edgecolors="none", rasterized=True, label="Hourly observation")
    ax.scatter(bins.index + 2.5, bins["median"], color="#D55E00", marker="D",
               s=25, label="Median in 5 °C bin")
    ax.set(xlabel="Outdoor temperature (°C)", ylabel=POWER_LABEL)
    ax.legend()
    save(fig, directory / "auxiliary_power_vs_temperature.png")


def monthly_diagnostic(predictions: pd.DataFrame, directory: Path) -> None:
    """Show changes across the full test period, including gaps between test months."""
    groups = list(predictions.groupby("horizon_hours"))
    fig, axes = plt.subplots(len(groups), 1, figsize=(7.5, 4.8), squeeze=False,
                             sharex=True, sharey=True, layout="constrained")
    columns = ["actual_kw", "ridge__power_weather", "hist_gradient_boosting__power_weather"]
    for axis, (horizon, test) in zip(axes[:, 0], groups):
        monthly = test.set_index("target_start")[columns].resample("MS").median()
        for column, color, marker in zip(columns, ("0.15", "#0072B2", "#D55E00"), ("o", "+", "s")):
            axis.plot(monthly.index, monthly[column], color=color, marker=marker, lw=1.3,
                      label=DISPLAY.get(column, "Observed"))
        axis.set_title(f"{horizon} h", loc="left", fontsize=10)
        axis.grid(axis="y", alpha=0.2)
    axes[0, 0].legend(ncols=3, loc="lower center", bbox_to_anchor=(0.55, 1),
                      frameon=False, fontsize=8)
    axes[-1, 0].xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    axes[-1, 0].xaxis.set_major_locator(mdates.AutoDateLocator(minticks=5, maxticks=12))
    fig.supylabel("Monthly median auxiliary power (kW)", fontsize=10)
    save(fig, directory / "monthly_forecasts.png")


def make_figures(hourly, predictions, metrics, directory: Path) -> dict:
    directory.mkdir(parents=True, exist_ok=True)
    periods = {str(horizon): forecast_trace(group, horizon, directory)
               for horizon, group in predictions.groupby("horizon_hours")}
    monthly_diagnostic(predictions, directory)
    skill_plot(metrics, directory)
    weather_ablation(metrics, directory)
    temperature_response(hourly, directory)
    return periods
