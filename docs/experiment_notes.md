# Forecasting mechanical/cooling-plant auxiliary power at ESIF

The analysis uses the manually supplied ESIF Parquet release from Clark and Strelka, National Laboratory of the Rockies. Predictions cover calendar 2024. [Source, attribution and audit](data_audit.md) · [Related work](related_work.md)

## Research question and study population

How accurately can an operator forecast hourly mean auxiliary electrical power one hour and one day ahead using completed measurements? Weather history could add information about fans and freeze protection beyond recent power demand. Persistence could also perform well when operation is stable. The sample is one HPC facility. The design measures forecast accuracy and associations. It cannot establish a change in electricity use, water use, or emissions.

## Issue time, target, and information set

Let `T` be the clock time when the operator issues a forecast. The most recent observed power covers `[T−1h, T)`. A forecast at horizon h predicts mean kW in `[T + (h−1) hours, T + h hours)`, where h is the integer horizon in hours. For example, a forecast issued at 09:00 predicts the 09:00–10:00 hour at h=1 and the following day's 08:00–09:00 hour at h=24. The target sums hourly means of cooling, HVAC and pump power. It includes freeze protection. See the [meter accounting check](data_audit.md).

Persistence uses the latest completed hour for both horizons. Previous-day seasonal naive uses the observation from exactly 24 hours before the target period. At h=24 its predictions coincide with persistence by construction.

The two fitted models use target and IT power at lags 0, 1, 2, 3, 6 and 24 hours, plus trailing 6-hour and 24-hour means ending at issue time. Sine/cosine pairs encode the issue hour and weekday. The weather ablation adds identically constructed historical outdoor temperature and relative humidity features. Each horizon uses complete cases across all feature sets, both baselines and the label. A missing weather record can therefore reduce the sample even for the power-only comparison. Neither PUE nor energy reuse enters the predictors. Observed history becomes available as each test origin arrives. Actual target-hour weather is unavailable to all models.

## Evaluation protocol

Choose folds once from the overlapping complete hourly measurements. A calendar year qualifies for final testing when the series spans that year, at least 95% of its hours have all four signals, and at least 7,008 complete hourly observations precede it. Use the latest qualifying year and fit only on earlier history. Otherwise, when measured overlap spans at least 270 days, use expanding training windows and full calendar-month test windows beginning four months after the first observed month's start. With shorter overlap, reserve the last quarter of the elapsed time span for testing. A short holdout may represent just one seasonal regime. Empty test folds are recorded. Insufficient training or validation history stops the run.

A target interval must lie wholly within its test window. Training labels must end at least 24 hours before the earliest retained test issue time under the default embargo. The inner validation set is the last 20% of eligible training origins by row count, with the same embargo on inner training labels. Select the candidate with lowest validation MAE, taking the first candidate on ties, and refit on the whole outer training sample. Each feature set uses exactly the same rows. Fold models stay fixed during their test window.

| Estimator | Candidates and fitting |
| --- | --- |
| Ridge | Standardize features on the current training partition. Compare alpha 1 and 10. |
| Histogram gradient boosting | Compare 7 and 15 maximum leaf nodes. Use 100 iterations, learning rate 0.06, minimum 20 samples per leaf, no early stopping, seed 42. |

Report MAE and RMSE in kW. Compute pooled errors directly from all held-out predictions. Skill is one minus model MAE divided by persistence MAE on identical rows. Positive values indicate lower error, negative values higher error. Skill is undefined at zero persistence MAE. R² is undefined for a constant target or a single observation. Seasonal scores group by meteorological season of the target start in the source clock. Overlapping lag windows and successive targets can produce correlated errors.

## Results on measured data

The 2024 calendar year qualified as the last complete holdout. The 2025 record ends in August. Training starts with the issue at 2016-06-13 07:00. Both feature sets selected Ridge alpha 1 and seven leaves for boosting at both horizons. A single annual fold makes pooled and fold scores identical.

| Horizon | Training rows | Last training label end | First and last test issues | Test rows |
| --- | ---: | --- | --- | ---: |
| 1 h | 30,217 | 2023-12-31 00:00 | 2024-01-01 00:00 to 2024-12-31 23:00 | 7,970 |
| 24 h | 29,597 | 2023-12-30 01:00 | 2023-12-31 01:00 to 2024-12-31 00:00 | 7,807 |

Target hours span January 1 through December 31, 2024 with gaps. The standalone baseline uses more origins because it needs fewer history fields. Every comparison below uses the matched sample for its horizon. [Predictions](../results/test_predictions.csv) · [All scores](../results/metrics.csv) · [Run settings and trials](../results/run_metadata.json)

| Horizon | Predictor | MAE (kW) | RMSE (kW) | R² | MAE skill |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 h | Persistence | 1.558 | 3.552 | 0.99763 | 0 |
| 1 h | Previous day | 7.150 | 14.170 | 0.96236 | −3.591 |
| 1 h | Ridge | 1.709 | 3.505 | 0.99770 | −0.097 |
| 1 h | Ridge + weather | 1.697 | 3.495 | 0.99771 | −0.090 |
| 1 h | Boosting | 90.688 | 105.404 | −1.08304 | −57.221 |
| 1 h | Boosting + weather | 91.442 | 106.280 | −1.11783 | −57.706 |
| 24 h | Persistence | 6.692 | 13.012 | 0.96844 | 0 |
| 24 h | Previous day | 6.692 | 13.012 | 0.96844 | 0 |
| 24 h | Ridge | 9.353 | 14.748 | 0.95945 | −0.398 |
| 24 h | Ridge + weather | 9.002 | 14.497 | 0.96082 | −0.345 |
| 24 h | Boosting | 96.293 | 111.123 | −1.30185 | −13.390 |
| 24 h | Boosting + weather | 100.066 | 115.228 | −1.47508 | −13.954 |

Persistence had the lowest pooled MAE at both horizons. At one hour, weather-enabled Ridge had the lowest RMSE. Adding historical weather reduced Ridge MAE by 0.012 kW at one hour and 0.351 kW at 24 hours. It increased boosting MAE by 0.754 and 3.772 kW, respectively. These are descriptive differences from a single holdout. Persistence MAE peaked in June–August at 3.38 and 10.97 kW. Weather-enabled Ridge edged ahead in that season at one hour (3.33 kW) but trailed at 24 hours (12.44 kW).

### Why the annual comparison differs from the January traces

Recorded HVAC power increased from 35.0 to 169.7 kW between the hours ending at 20:00 and 21:00 on March 28. Its monthly median rose from 12.1 kW in March to 201.1 kW in April. The source cannot establish whether equipment operation, metering or another change explains the shift. At one hour, 6,084 of 7,970 test labels exceeded the maximum training label of 121.53 kW. At 24 hours, 5,961 of 7,807 exceeded 120.41 kW. The fixed tree models underpredicted the higher levels. For example, in April the median one-hour weather-enabled boosting forecast was 109.6 kW against 237.6 kW observed on matched hours. Large level differences also affect interpretation of annual R².

![Monthly measured and predicted median power](../results/figures/monthly_forecasts.svg)

Across the full record, median auxiliary power was 32.2 kW at −25 to −20 °C (102 hours), 35.1 kW at 10 to 15 °C (9,069 hours), and 65.7 kW at 35 to 40 °C (135 hours). The bins show higher demand at the hot end and no consistent upturn toward the coldest bin. Equipment changes and unequal coverage complicate the relationship. Individual trace-heater consumption cannot be recovered from these aggregate measurements. [Temperature bins](../results/figures/temperature_bins.csv)

## Figure captions

| Filename in `results/figures/` | Caption |
| --- | --- |
| `forecast_1h.png`, `forecast_24h.png` | Observed and forecast hourly mean auxiliary power during the first uninterrupted seven-day test segment within a fold. If no such segment exists, use the earliest longest contiguous segment. Both weather-enabled ML models appear in the lower panel. At 24 hours the two baseline lines overlap. |
| `monthly_forecasts.png` | Monthly medians of observations and weather-enabled forecasts on the matched 2024 target hours at each horizon. The January traces precede the March shift. |
| `mae_skill.png` | MAE skill versus same-horizon persistence. Diamonds show the single annual fold, which equals the pooled estimate. A zero denominator leaves the corresponding symbol absent. |
| `weather_ablation.png` | Pooled MAE of each fitted model with power and time features and with observed outdoor weather added, evaluated on matched origins within each horizon. |
| `auxiliary_power_vs_temperature.png` | Concurrent outdoor temperature and auxiliary power for valid paired hours across the full record. Diamonds indicate medians in 5 °C bins. Counts, medians and means are saved in `temperature_bins.csv`. Cold-weather changes can be consistent with trace-heater operation, but the available category includes other equipment. |

## Candidate manuscript paragraph

We evaluated direct forecasts of hourly mean mechanical/cooling-plant auxiliary power using public measurements from the ESIF high-performance computing facility. Models trained on earlier observations were held fixed through 2024. Persistence achieved mean absolute errors of 1.56 kW at one hour (7,970 forecasts) and 6.69 kW at 24 hours (7,807 forecasts). Adding historical weather reduced Ridge errors from 1.71 to 1.70 kW and from 9.35 to 9.00 kW, respectively. Histogram gradient boosting substantially underpredicted demand following a late-March increase in recorded HVAC power. Approximately 76% of evaluated targets exceeded the maximum training label at each horizon. These results highlight the challenge of forecasting across changes in measured facility loads.

## Reproduction and follow-up

Run the [setup and CLI commands](../README.md) with the two files identified by SHA-256 in the audit. Two full runs produced byte-identical metrics and predictions. The selected traces cover January 1–7 inclusive. PNGs are generated locally and the corresponding SVGs are included in the repository.

Confirm the March meter history with the data provider. A subsequent rolling-retraining study could test how quickly models adapt following a level change. It would answer a different operational question from this fixed annual holdout. Extrapolation to dedicated AI facilities requires independent validation.
