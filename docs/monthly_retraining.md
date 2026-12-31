# ESIF forecast adaptation after the March 2024 HVAC change

## What changed in the measurements?

The power record has a 17 h 36 min gap ending March 28 at 15:39 on the timezone-naive source clock. At 19:42:02 HVAC read 4.02 kW. The next record, at 19:45:06, read 123.64 kW. Pump power simultaneously went from 1.26 to 38.16 kW, outdoor cooling from 0 to 6.16 kW and IT from 3,678 to 3,575 kW. The three-minute sampling gap limits timing precision. A missing record does not establish an equipment outage.

The hourly mean HVAC reading rose from 35.0 to 169.7 to 204.1 kW over the hours starting at 19:00, 20:00 and 21:00. Concurrent outdoor temperatures were 15.30, 15.38 and 15.44 °C. Neither IT load nor temperature showed a comparable upward step. Medians across two descriptive 14-day windows excluding March 27–28 show that the higher HVAC level persisted. Each column uses the same complete hours within a window. Medians of components need not sum to the median total.

| Window, inclusive | Hours | HVAC kW | Pumps kW | Outdoor cooling kW | Mechanical kW | IT kW | Outdoor °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mar 13–26 | 335 | 12.10 | 46.38 | 4.33 | 62.36 | 3,641 | 4.23 |
| Mar 29–Apr 11 | 336 | 202.14 | 24.92 | 5.01 | 233.57 | 3,596 | 8.39 |

![Hourly HVAC, IT and outdoor temperature, with gaps and a dashed line at the first March 28 HVAC reading above 100 kW](../results/comparison/transition.svg)

NLR includes fan walls, electrical-room fan coils and makeup air in HVAC. A June 11, 2024 operations notice reports planned outages associated with increasing ESIF electrical and cooling capacity from 5 to 7.5 MW. The notice gives no specific link to March 28. Equipment operation, controls, metering coverage and data acquisition changes remain possible explanations. PUE uses the same components, so its simultaneous rise cannot independently establish the cause. [NLR meter definitions](https://www.nlr.gov/computational-science/measuring-efficiency-pue) · [NLR operations notice](https://www.nlr.gov/hpc/announcements/continuity-operations-plan) · [Hourly audit](../results/comparison/transition_hours.csv) · [Window medians](../results/comparison/window_medians.csv)

## Matched retrospective comparison

The original experiment fit once before 2024. This follow-up was motivated by seeing its errors. Both protocols use the same 2024 observations, so the follow-up is exploratory. For each target month and horizon, expand the training history from 2016 through labels ending at least 24 hours before the first eligible forecast issue. Repeat the original chronological inner validation and refit all four learned variants. Use newly observed history at each issue. The same target, features, candidate grids, missingness rules and seeds apply. January predictions match within rounding. The comparison checks identical timestamps, labels and baselines, with 7,970 one-hour and 7,807 day-ahead forecasts. Pooled MAE weights every eligible forecast equally.

| Predictor | Fixed 1 h | Monthly 1 h | Fixed 24 h | Monthly 24 h |
| --- | ---: | ---: | ---: | ---: |
| Persistence | 1.558 | 1.558 | 6.692 | 6.692 |
| Previous day | 7.150 | 7.150 | 6.692 | 6.692 |
| Ridge | 1.709 | 1.610 | 9.353 | 7.229 |
| Ridge + weather | 1.697 | 1.607 | 9.002 | 7.210 |
| Boosting | 90.688 | 9.255 | 96.293 | 18.243 |
| Boosting + weather | 91.442 | 9.741 | 100.066 | 22.230 |

All entries are MAE in kW. Monthly refitting reduced weather-enabled boosting MAE by 89.35% and 77.78% relative to the fixed model. Weather-enabled Ridge improved by 5.30% and 19.90%, but its pooled MAE remained 3.19% and 7.75% above persistence. At one hour it had lower RMSE (3.435 versus 3.552 kW) and lower MAE in May through September. Weather reduced monthly Ridge MAE by just 0.003 and 0.019 kW and increased monthly boosting MAE. The differences are descriptive. Temporal dependence and a single year limit inference.

![Monthly MAE for fixed and refitted weather-enabled models versus persistence. Each panel has its own vertical scale.](../results/comparison/retraining.svg)

The one-hour matched sample skips target starts after March 27 21:00 until March 29 17:00 because history was incomplete. Day-ahead forecasts cover March 28 at 19:00, 20:00 and 21:00 using earlier observations. Counting from the 19:00 transition hour, only 31 one-hour and three day-ahead labels were eligible for the April fits. The April training cutoffs were March 31 00:00 and March 28 22:00, respectively. With monthly refitting, weather-enabled boosting MAE fell from 59.54 to 11.81 kW at one hour and from 136.44 to 20.10 kW at 24 hours between April and May. Performance varied again in later months. These observations document adaptation after the shift and cannot establish advance detection.

## Candidate manuscript text

In a retrospective comparison on identical 2024 forecast origins, monthly expanding-window retraining reduced the mean absolute error of weather-enabled histogram gradient boosting from 91.44 to 9.74 kW at one hour and from 100.07 to 22.23 kW at 24 hours. Recorded HVAC demand rose sharply in late March, with median power increasing from 12.1 to 202.1 kW across two adjacent 14-day windows separated by the transition. Persistence retained the lowest pooled mean absolute error at both horizons (1.56 and 6.69 kW). Missing telemetry limited evaluation during the transition. These findings concern the robustness of forecasts at a single HPC facility.

## Reproduction

From the repository root after [setup](../README.md), run the fixed and monthly configurations followed by the paired analysis. The last command uses the default raw and processed paths. [Annual methods](experiment_notes.md) · [Monthly scores](../results/monthly/metrics.csv) · [Paired errors](../results/comparison/paired_mae.csv) · [Training and tuning record](../results/monthly/run_metadata.json)

```sh
python -m esif_forecasting.cli run --config configs/default.yaml
python -m esif_forecasting.cli run --config configs/monthly.yaml
python -m esif_forecasting.comparison
```

For a stronger validation, freeze both protocols before evaluating January–July 2025 (August is partial). Compare paired error differences with time-block uncertainty estimates. Ask the facility team about meter mappings, commissioning logs, and the clock convention on March 27–28.
