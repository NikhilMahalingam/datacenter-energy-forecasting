# Forecast accuracy in January–July 2025

Monthly Ridge with historical weather had the lowest pooled mean absolute error (MAE) at both horizons in 2025. Persistence had the lowest MAE during the same months of 2024. Differences between fixed and monthly Ridge in 2025 were small. Comparing these years tests transfer over time at one HPC facility. The 2024 comparison includes the March change in recorded HVAC load.

## Design and sample

We froze the [validation protocol](validation_protocol.md) in commit `d68c87c` before computing 2025 scores. The 2025 series had already appeared in descriptive plots. We evaluated two direct horizons for the hourly mean of cooling, HVAC and pump power in kW. Inputs were available by forecast issue time, assuming prompt reporting. The target includes freeze protection. We excluded the incomplete August record from evaluation. [Data audit](data_audit.md) · [Original methods](experiment_notes.md) · [March investigation](monthly_retraining.md)

For each year, the fixed model used eligible earlier history and stayed fixed throughout evaluation. The expanding model repeated training and chronological tuning at each target month. For 2025, both protocols started with 38,187 one-hour training rows and 37,404 day-ahead rows. The last training labels ended at 00:00 on December 31 and 01:00 on December 30, 2024, respectively. The July fits used 42,289 and 41,521 rows. All fits and validation splits enforced the 24-hour embargo from the earliest eligible issue. The original feature sets, grids and filtering rules were retained.

All models used identical eligible origins within a year and horizon. Of 5,088 potential target hours in January–July 2025, 4,711 and 4,657 remained at one hour and 24 hours respectively. The comparison period in leap year 2024 retained 4,657 and 4,584 of 5,112 hours. Gaps differ by horizon. We computed 2024 scores from the archived predictions, restricting target dates before calculating errors. The forecasts for 2025 incorporate prior 2024 measurements.

## Comparison by target period

All errors below are pooled MAE in kW. Weather adds observed temperature and humidity history to power and calendar features. At 24 hours, previous-day and persistence predictions coincide.

| Predictor | Jan–Jul 2024, 1 h | Jan–Jul 2025, 1 h | Jan–Jul 2024, 24 h | Jan–Jul 2025, 24 h |
| --- | ---: | ---: | ---: | ---: |
| Persistence | **1.591** | 1.712 | **6.712** | 6.153 |
| Previous day | 7.078 | 6.158 | 6.712 | 6.153 |
| Fixed Ridge | 1.709 | 1.621 | 8.664 | 5.966 |
| Fixed Ridge + weather | 1.703 | 1.604 | 8.439 | 5.946 |
| Monthly Ridge | 1.666 | 1.614 | 7.533 | 5.963 |
| Monthly Ridge + weather | 1.663 | **1.597** | 7.455 | **5.942** |
| Fixed boosting | 73.330 | 8.291 | 78.559 | 22.361 |
| Fixed boosting + weather | 73.832 | 7.489 | 80.861 | 26.095 |
| Monthly boosting | 12.890 | 3.814 | 23.510 | 9.257 |
| Monthly boosting + weather | 13.810 | 3.698 | 30.017 | 10.077 |

Full-year 2024 persistence MAE was 1.558 and 6.692 kW, compared with 1.607 and 7.210 kW for monthly Ridge with weather. Full-year and matched-season scores include MAE, RMSE, R² and persistence-relative skill. [Period metrics](../results/validation/period_metrics.csv) · [Fixed 2025](../results/2025/fixed/metrics.csv) · [Monthly 2025](../results/2025/monthly/metrics.csv)

## Paired uncertainty estimates

Values are differences in MAE in kW, first method minus second, followed by pointwise 95% percentile intervals. Negative values favor the first method. We used 10,000 circular block resamples of seven consecutive calendar days with seed 42. Each replicate used identical calendar blocks across methods and retained actual missingness. We truncated the final block to preserve calendar length and divided total absolute loss by the number of valid sampled hours. Blocks can wrap from the end of the evaluation period to its start. Models were held fixed during resampling.

| Contrast | 1 h | 24 h |
| --- | ---: | ---: |
| 2024 Jan–Jul monthly Ridge + weather minus persistence | +0.073 [−0.028, +0.199] | +0.743 [+0.138, +1.552] |
| 2025 Jan–Jul monthly Ridge + weather minus persistence | −0.116 [−0.186, −0.053] | −0.211 [−0.395, −0.042] |
| 2025 fixed Ridge + weather minus persistence | −0.108 [−0.174, −0.049] | −0.208 [−0.393, −0.041] |
| 2025 monthly minus fixed Ridge, both with weather | −0.008 [−0.014, −0.003] | −0.003 [−0.012, +0.007] |
| 2025 monthly Ridge with minus without weather | −0.018 [−0.027, −0.010] | −0.020 [−0.077, +0.038] |
| 2025 monthly minus fixed boosting, both with weather | −3.791 [−4.806, −2.785] | −16.018 [−18.715, −13.033] |

![Ridge MAE differences versus persistence for both January–July windows. Dots are pooled estimates, lines are paired intervals, and the dashed line indicates equal MAE.](../results/validation/ridge_intervals.svg)

For 2025 monthly Ridge with weather versus persistence, the three-day intervals were [−0.168, −0.067] and [−0.401, −0.040] kW. Fourteen-day intervals were [−0.201, −0.040] and [−0.430, −0.046] kW. All excluded zero. Relative MAE reductions were 6.75% and 3.42%, calculated using persistence MAE as denominator. Both fixed and monthly Ridge improved on persistence. The isolated contributions of monthly refitting and weather at 24 hours were uncertain. Boosting benefited substantially from refitting but trailed persistence at both horizons.

Separate calendar draws for each year gave 2025 minus 2024 differences in monthly weather-enabled Ridge MAE of −0.067 [−0.693, +0.577] and −1.513 [−4.203, +1.087] kW. These intervals include zero. The within-year pairing answers a different question from absolute improvement across years. Yearly training histories overlap and operating conditions differ. The intervals summarize variability conditional on the observed forecasts. Seasonality, structural changes, missing intervals and the choice of block length limit generalization. Intervals are pointwise across multiple comparisons. [All contrasts and sensitivity results](../results/validation/mae_intervals.csv)

## Candidate manuscript paragraph

On the ESIF January–July 2025 temporal validation sample, monthly refitted Ridge regression with historical weather achieved mean absolute errors of 1.60 kW at one hour and 5.94 kW at 24 hours, compared with 1.71 and 6.15 kW for persistence. Paired seven-day block-bootstrap estimates of the MAE differences were −0.116 kW (95% interval −0.186 to −0.053) and −0.211 kW (−0.395 to −0.042), respectively. Persistence had lower point estimates during the corresponding months of 2024, which included a large recorded HVAC load shift. Fixed Ridge achieved similar accuracy to monthly Ridge in 2025. These results suggest that the relative performance of simple forecasts depends on the evaluation period. The study measures forecast error at a single facility and cannot establish energy or emissions savings.

## Reproduction

From the repository root, use the [tested environment and raw inputs](../README.md). The bootstrap reads the committed 2024 fixed and monthly predictions and both 2025 runs. To regenerate 2024 as well, first follow the [2024 instructions](monthly_retraining.md#reproduction).

```sh
python -m esif_forecasting.cli run --config configs/validation_fixed.yaml
python -m esif_forecasting.cli run --config configs/validation_monthly.yaml
python -m esif_forecasting.bootstrap
python -m pytest -q
```

The temperature plots in the run folders summarize the entire descriptive record. Forecast traces and scores are specific to each validation window. The bootstrap settings are in [bootstrap.yaml](../configs/bootstrap.yaml).
