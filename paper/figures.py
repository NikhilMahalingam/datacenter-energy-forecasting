"""Build single-column vector figures from the published forecast tables."""

from pathlib import Path

import matplotlib.dates as dates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PAPER = Path(__file__).resolve().parent
RESULTS = PAPER.parent / "results"
BLUE = "#006697"
ORANGE = "#b8430a"
plt.rcParams.update({"font.size": 8, "pdf.fonttype": 42, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.linewidth": 0.6,
                     "xtick.major.size": 2.5, "ytick.major.size": 2.5})


def save(fig, name):
    path = PAPER / "figures" / f"{name}.pdf"
    path.parent.mkdir(exist_ok=True)
    fig.savefig(path, bbox_inches="tight", pad_inches=0.02, metadata={"CreationDate": None})
    plt.close(fig)


def transition():
    data = pd.read_csv(RESULTS / "comparison/transition_hours.csv", parse_dates=["target_start"])
    fig, axes = plt.subplots(2, 1, figsize=(3.5, 1.85), sharex=True, layout="constrained")
    for ax, signal, label in zip(axes, ["hvac_kw", "it_power_kw"], ["HVAC (kW)", "IT (MW)"]):
        scale = 1000 if signal == "it_power_kw" else 1
        ax.plot(data.target_start, data[signal] / scale, color=BLUE, lw=1)
        ax.axvline(pd.Timestamp("2024-03-28 19:45"), color=ORANGE, ls="--", lw=0.9)
        ax.set_ylabel(label)
        ax.grid(axis="y", color="0.9", lw=0.5)
    axes[-1].xaxis.set_major_locator(dates.DayLocator(interval=2))
    axes[-1].xaxis.set_major_formatter(dates.DateFormatter("%b %d"))
    save(fig, "transition")


def adaptation():
    data = pd.read_csv(RESULTS / "comparison/paired_mae.csv")
    data = data[(data.period != "all") & (data.horizon_hours == 24)]
    tree = data[data.model == "hist_gradient_boosting__power_weather"]
    baseline = data[data.model == "persistence"]
    months = np.arange(1, 13)
    fig, ax = plt.subplots(figsize=(3.5, 1.85), layout="constrained")
    ax.plot(months, tree.fixed_mae_kw, "s--", color=ORANGE, label="Fixed", ms=3, lw=1)
    ax.plot(months, tree.monthly_mae_kw, "o-", color=BLUE, label="Monthly", ms=3, lw=1)
    ax.plot(months, baseline.fixed_mae_kw, "^:", color="0.15", label="Persistence", ms=3, lw=1)
    ax.set(xticks=months, xticklabels=list("JFMAMJJASOND"), ylabel="24 h MAE (kW)", ylim=(0, 155))
    ax.grid(axis="y", color="0.9", lw=0.5)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncols=3, frameon=False,
              handlelength=1.7, columnspacing=1.2, borderaxespad=0)
    save(fig, "adaptation")


def intervals():
    data = pd.read_csv(RESULTS / "validation/mae_intervals.csv")
    data = data[(data.block_days == 7) & (data.second == "persistence")
                & (data["first"] == "monthly_ridge__power_weather")]
    fig, axes = plt.subplots(1, 2, figsize=(3.5, 1.45), sharey=True, layout="constrained")
    for ax, horizon in zip(axes, [1, 24]):
        ax.axvline(0, color="0.35", ls="--", lw=0.8)
        for y, (year, color) in enumerate([(2025, BLUE), (2024, ORANGE)]):
            point = data[(data.period == f"{year}_Jan_Jul") & (data.horizon_hours == horizon)].iloc[0]
            ax.hlines(y, point.lower_kw, point.upper_kw, color=color, lw=1.5)
            ax.plot(point.difference_kw, y, "o" if y == 0 else "s", color=color, ms=4)
        ax.set(yticks=[0, 1], yticklabels=["2025", "2024"], ylim=(-0.6, 1.6))
        ax.set_title(f"{horizon} h", fontsize=8, pad=2)
    axes[0].set_xticks([-0.2, 0, 0.2])
    axes[1].set_xticks([-0.5, 0, 0.5, 1, 1.5])
    fig.supxlabel("MAE difference (kW)", fontsize=8)
    save(fig, "intervals")


def monthly_differences():
    fig, axes = plt.subplots(2, 1, figsize=(3.5, 2.35), sharex=True, layout="constrained")
    for year, folder, color, marker in [(2024, "monthly", ORANGE, "s"),
                                         (2025, "2025/monthly", BLUE, "o")]:
        data = pd.read_csv(RESULTS / folder / "test_predictions.csv", parse_dates=["target_start"])
        data["month"] = data.target_start.dt.month
        data = data.loc[data.month <= 7]
        ridge = (data.actual_kw - data.ridge__power_weather).abs()
        difference = ridge - (data.actual_kw - data.persistence).abs()
        for axis, horizon in zip(axes, [1, 24]):
            monthly = difference[data.horizon_hours == horizon].groupby(data.month).mean()
            axis.plot(monthly.index, monthly, color=color, marker=marker, lw=1, ms=3,
                      label=str(year), ls="--" if year == 2024 else "-")
    for axis, horizon in zip(axes, [1, 24]):
        axis.axhline(0, color="0.25", lw=0.6)
        axis.set_ylabel(f"{horizon} h (kW)")
        axis.grid(axis="y", color="0.9", lw=0.5)
    axes[0].legend(loc="upper right", ncols=2, frameon=False, handlelength=1.4, columnspacing=0.8)
    axes[1].set_xticks(range(1, 8), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul"])
    save(fig, "monthly")


def load_deciles():
    data = pd.read_csv(RESULTS / "extensions/deciles.csv")
    fig, axes = plt.subplots(2, 1, figsize=(3.5, 2.55), sharex=True, layout="constrained")
    for ax, horizon in zip(axes, [1, 24]):
        sample = data[(data.year == 2025) & (data.horizon == horizon)]
        for signal, label, color, marker in [("persistence", "At issue", BLUE, "o"),
                                             ("actual_kw", "At target", ORANGE, "s")]:
            rows = sample[sample.signal == signal]
            ax.plot(rows.decile, rows.ridge - rows.persistence, color=color, marker=marker,
                    ms=3, lw=1, label=label, ls="--" if signal == "actual_kw" else "-")
        ax.axhline(0, color="0.3", lw=0.6)
        ax.grid(axis="y", color="0.9", lw=0.5)
        ax.set_ylabel(f"{horizon} h (kW)")
    axes[0].legend(ncols=2, loc="lower left", frameon=False, handlelength=1.5)
    axes[1].set(xticks=range(1, 11), xlabel="Mechanical load decile (low to high)")
    save(fig, "deciles")


if __name__ == "__main__":
    load_deciles()
    monthly_differences()
    transition()
    adaptation()
    intervals()
