# ESIF auxiliary-power forecasting

Direct 1-hour and 24-hour forecasts of mean mechanical/cooling-plant auxiliary power at the National Laboratory of the Rockies ESIF high-performance computing facility.

## IEEE conference paper

[Read the five-page paper](paper/main.pdf) · [LaTeX source](paper/main.tex) · [Figure script](paper/figures.py)

From the repository root, run `tectonic paper/main.tex` to rebuild the PDF with the included figures. To regenerate the figures first, install the project dependencies and run `python paper/figures.py`. The script reads the committed result tables and requires no raw telemetry.

## Robustness and operating trade-offs

[Reproduce the extensions](docs/extensions.md) · [Results](results/extensions/) · [Citation checks](docs/sources.md)

After adjustment across 16 original comparisons, only the one-hour Ridge advantage over persistence remained clear in 2025. Day-ahead Ridge reduced average absolute error but increased mean shortfall. Forecasting changes sharply reduced the error of boosted trees in the shift period. These follow-up analyses reuse both evaluation periods.

## Original January–July 2025 validation

Monthly Ridge with weather reduced mean absolute error relative to persistence by 6.75% at one hour and 3.42% at 24 hours. The pointwise paired 95% intervals excluded zero across three-, seven- and fourteen-day blocks. Fixed Ridge achieved similar accuracy. Persistence had the lowest MAE during the corresponding months of 2024. [Paper notes, limitations and reproduction commands](docs/validation_results.md) · [Period metrics](results/validation/period_metrics.csv) · [Bootstrap intervals](results/validation/mae_intervals.csv)

![Ridge minus persistence on the same months in both years](results/validation/ridge_intervals.svg)

## Monthly retraining follow-up

On the same 2024 hours, monthly refitting reduced weather-enabled boosting MAE from 91.44 to 9.74 kW at one hour and from 100.07 to 22.23 kW at 24 hours. Persistence still had the lowest pooled MAE. [March HVAC investigation, paired comparison and reproduction commands](docs/monthly_retraining.md)

![Monthly error comparison](results/comparison/retraining.svg)

## 2024 holdout results

Persistence gave the lowest mean absolute error at both horizons. The study used one fixed model per horizon and feature set, with training and tuning confined to earlier data.

| Model | 1 h MAE (kW) | 24 h MAE (kW) |
| --- | ---: | ---: |
| Persistence | **1.558** | **6.692** |
| Previous day | 7.150 | 6.692 |
| Ridge | 1.709 | 9.353 |
| Ridge with weather | 1.697 | 9.002 |
| Histogram gradient boosting | 90.688 | 96.293 |
| Histogram gradient boosting with weather | 91.442 | 100.066 |

The HVAC series shifted sharply in late March. Approximately 76% of evaluated targets exceeded the maximum training label at each horizon. See the [experiment notes](docs/experiment_notes.md) for interpretation, seasonality and limitations, the [data audit](docs/data_audit.md) for meter accounting, and the [metrics](results/metrics.csv) for all scores.

![Monthly median observations and weather-enabled forecasts](results/figures/monthly_forecasts.svg)

## Setup

Use Python 3.11 or later. Create a virtual environment with `python -m venv .venv`, activate it, and run:

```sh
python -m pip install -e ".[dev]"
python -m pytest -q
python -m esif_forecasting.cli download
python -m esif_forecasting.cli inspect
```

The [OEDI dataset catalog](https://data.openei.org/submissions/8616) and [NLR catalog](https://data.nlr.gov/submissions/300) each list ESIF DC Power Metrics and Outside Weather Station files in Parquet and zipped CSV formats. If automatic retrieval fails, open either catalog, download one file for each series, and keep the original catalog or browser filenames under `data/raw/`. For renamed files or another directory, supply both paths explicitly:

```sh
python -m esif_forecasting.cli inspect --power path/to/power.parquet --weather path/to/weather.csv.zip
```

For the tested Python 3.11 dependency versions, use `python -m pip install -c requirements-tested.txt -e ".[dev]"`. Run commands from the repository root with the virtual environment active.

## Forecasts and outputs

```sh
python -m esif_forecasting.cli baseline
python -m esif_forecasting.cli run --config configs/default.yaml
```

Both commands accept the same explicit `--power` and `--weather` paths as `inspect`. The standalone baseline writes its eligible naive forecasts to `results/baseline_predictions.csv`. Use the baselines in the full run for comparisons with ML because the full run restricts every model to the same eligible origins within a horizon.

| Output of the full run | Contents |
| --- | --- |
| `data/processed/audit.json`, `hourly.parquet` | Source hashes, schema and quality checks, monthly counts, PUE residuals, and the hourly table indexed by completed hour end. |
| `results/test_predictions.csv` | One row per horizon, fold and forecast issue time. Includes target interval start/end, observed kW and all six predictions. |
| `results/metrics.csv` | Fold, season and pooled MAE, RMSE, R² and same-sample persistence skill. Undefined scores have empty fields. |
| `results/run_metadata.json` | Feature names, configuration, source audit, versions, runtime, fold and tuning details, and trace intervals. |
| `results/figures/` | Two forecast traces, a monthly diagnostic, skill and weather comparisons, and an outdoor temperature diagnostic with a companion bin summary. |

The target sums hourly mean `cooling_kw`, `hvac_kw` and `pump_kw`, including freeze protection. The run writes 300 dpi PNGs locally and tracks their SVG counterparts with the derived CSV and JSON files. Raw and processed telemetry stay local. The public download endpoints previously failed, so use the manual path if needed. [Related work](docs/related_work.md)

Derived data and figures credit Struan Clark and Justin Strelka, *NLR HPC Facility Power Usage Effectiveness (PUE) Data*, National Laboratory of the Rockies, [DOI 10.7799/3015212](https://doi.org/10.7799/3015212), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes include filtering, hourly aggregation, forecast modeling and evaluation.
