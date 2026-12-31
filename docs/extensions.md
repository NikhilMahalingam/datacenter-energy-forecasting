# Forecast robustness and directional errors

The [2025 protocol](validation_protocol.md) predates scoring. We designed the following analyses after inspecting the forecasts, including preliminary high-load and month contributions. Treat the extensions as exploratory. Independent evaluation would require fresh data.

## Reproduction

Use the [tested environment](../README.md#setup) from the repository root. The committed predictions suffice for all diagnostics and figures. To repeat training, first run the [2024](monthly_retraining.md#reproduction) and [2025](validation_results.md#reproduction) workflows from the original inputs. They also produce data/processed/hourly.parquet. Then run:

```sh
python -m esif_forecasting.extensions
```

Recalculate uncertainty, render the figures, check all tables, then build the paper with Tectonic:

```sh
python -m esif_forecasting.robustness
python paper/figures.py
python -m pytest -q
tectonic paper/main.tex
```

The [predictions](../results/extensions/predictions.csv) cover 18,609 horizon and issue pairs. Training uses the monthly configuration, single-threaded numerical libraries and seed 42. The pipeline checks every original timestamp, label and persistence reading before scoring. The [fit log](../results/extensions/fits.csv) records the selected parameter and time limits for 112 fits. The embargo applies before the first eligible issue of each target month and before internal validation. Earlier lags may precede the rolling label window.

## Interpreting the files

- In [diagnostics](../results/extensions/diagnostics.csv), ridge and level_boost are the original monthly weather-enabled fits. Autoregression uses only six mechanical lags including lag zero and two means. Rolling ridge limits training labels to the last 90 calendar days, including the cutoff. Residual boosting uses the full predictors and learns the change relative to persistence. The remaining expanding models use all eligible history.
- The paired subset identifies explicit comparisons by model and reference. For delay comparisons, the latest sensor reading is one hour older at training and evaluation. Matched rows include both prompt and delayed features. A missing stale forecast remains blank. No future information fills a gap.
- Shortfall averages max(actual minus forecast, 0) over all selected hours. The asymmetric score adds shortfall to absolute error. Both are in kW or weighted kW. Neither measures energy saved or actual unmet demand.
- [Deciles](../results/extensions/deciles.csv) group load by realized target or persistence at issue. High subsets use inclusive empirical 90th percentiles per year and horizon. Both sets of cutoffs use the full evaluation period. A prospective policy would need thresholds fixed in advance.
- Each paired contrast uses circular seven-day calendar blocks and 10,000 draws. Conditional scores resample fixed subset indicators with losses. All draws included eligible observations. The percentile intervals are pointwise. Independent draws between diagnostic groups can shift endpoints slightly from the original bootstrap.
- [Adjusted intervals](../results/extensions/adjusted.csv) use seed 42, 100,000 draws and Bonferroni tails of 0.0015625 for the 16 original 2025 comparisons against persistence. They address selection within that family only. Seasonality and shifts can affect bootstrap coverage.
- [Month omissions](../results/extensions/omissions.csv) remove one target month from scoring without changing later fits. They measure sensitivity to pooling. The original and extended periods share training data.

## Implications

In January–July 2024, changing the boosting response cut day-ahead MAE from 30.017 to 7.985 kW, still above persistence at 6.712. In 2025, one-hour rolling ridge edged expanding ridge by 0.047 kW but the paired interval included zero. Day-ahead target-only regression came within 0.014 kW of full ridge. This limits the case for additional sensors solely to improve average error.

At 24 hours in 2025, ridge lowered MAE by 0.211 kW but increased mean shortfall by 0.140 kW. In the top decile at issue, the same trade-off grew to 2.258 kW less MAE and 1.207 kW more shortfall. Selecting high realized loads instead produced a small 0.038 kW increase in MAE with a wide interval spanning zero. The selected hours differ. Results support evaluating error direction and a calibrated reserve policy on new data.

The facility has documented capacity work, but its timing relative to March 28 remains unresolved. Confirm the clock, meter mapping, equipment changes and reporting delay with the facility before attributing the shift to a cause.
