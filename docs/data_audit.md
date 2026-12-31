# ESIF measurement audit

Struan Clark and Justin Strelka, *NLR HPC Facility Power Usage Effectiveness (PUE) Data*, National Laboratory of the Rockies. The NLR record dates the release to 2025 and the OEDI update to January 29, 2026. The catalog listed CC BY 4.0 on November 21, 2026. The files were supplied manually and analyzed on December 31, 2026 UTC. Their original download date is unknown. Derived tables and plots use filtering, resampling, temperature conversion and forecasting. [OEDI](https://data.openei.org/submissions/8616) · [NLR](https://data.nlr.gov/submissions/300) · [DOI](https://doi.org/10.7799/3015212) · [License](https://creativecommons.org/licenses/by/4.0/)

| Input | Bytes | Rows | SHA-256 |
| --- | ---: | ---: | --- |
| `esif.influx.buildingData.PUE.combined.parquet` | 109,685,321 | 4,569,543 | `19cd12405dde9144b1a360e8c8418666c399a3d0d15a7f846880d71ab22f9dd4` |
| `esif.influx.buildingData.outside.combined.parquet` | 58,865,468 | 4,034,917 | `97b424993fa77a15117fb2c4659a2c327fc83280f943fab47d9036260289a6a0` |

The November retrieval attempts failed DNS lookup on data.nrel.gov and returned HTTP 503 on data.nlr.gov for both series in Parquet and zipped CSV. The loader accepts catalog names and these browser filenames. The [run metadata](../results/run_metadata.json) includes raw field types, counts, interval distributions, complete month-by-month coverage and validation trials.

## Clock, coverage and validity

Power spans 2015-11-10 03:00:01 to 2025-08-29 04:35:08.461. Weather contains one isolated 1970-01-01 zero record before 2016-06-12 06:00:18 through 2025-08-29 18:51:19.790. The weather grid is limited to the power period. Both microsecond timestamp fields are sorted, unique, complete and timezone-naive. Retain the supplied clock. The timezone, daylight-saving treatment and any reporting latency remain unverified. The forecast assumes observations are available by hour end.

The modal interval was 60 seconds for both series (1,351,518 power and 1,224,317 weather intervals). Jitter is common and 212,008 weather intervals were exactly two minutes. Only 963,923 timestamps matched exactly. Aggregate each signal separately in left-closed clock hours labeled by end time, retaining arithmetic means with at least 45 valid samples. Join identical hour ends on the full power grid without filling. The fixed count threshold excludes sparse intervals and can disproportionately drop periods of lower reporting frequency.

| Signal (float64) | Missing | Negative |
| --- | ---: | ---: |
| it_power_kw | 136,488 | 0 |
| cooling_kw | 136,502 | 113 |
| hvac_kw | 136,510 | 428 |
| pump_kw | 136,487 | 475 |
| outdoor_air_temp | 1,077 | 11,768 |
| outdoor_air_humidity | 981 | 0 |

Mask negative kW and nonfinite readings. Retain subzero temperatures. The actual weather columns use `outdoor_`, mapped to `outside_` internally. No finite values exceeded the screening bounds of −100 to 150 °F and 0–100% RH. Convert °F to °C using (°F − 32) × 5/9. Additional power fields include float64 PUE, plug and light power, energy_reuse and ere. Both files contain tags and day, and weather also has unit. PUE has 799 missing and four negative entries. Positive spikes include 2,516.37 kW on the cooling meter in December 2019 and 5,071.57 kW on HVAC in October 2023. The primary analysis retains positive readings without a verified instrument limit. Arithmetic means can be sensitive to spikes.

## Meter accounting

Use **cooling_kw + hvac_kw + pump_kw** in mean kW, requiring all three hourly means. Catalog boundaries cover outdoor fans, freeze-protection trace heaters and a dedicated tower filter pump, indoor HVAC equipment, and separate water-loop and boost pumps. The 2.67 kW tower filter allocation is already in cooling. No adjustment was applied.

For 4,432,570 complete nonnegative meter rows with positive IT load and reported PUE, compare reported PUE with 1 + (mechanical + plugs and lights) / IT. Median absolute discrepancy was 0.000176 and the 95th percentile was 0.000468. Omitting pump power increased these to 0.011228 and 0.028956. This supports the published accounting. PUE may itself derive from these meters, so this check cannot independently verify calibration or continuity of equipment coverage.

## Hours by start date

Of 85,922 grid hours, 72,286 had a valid target and 57,443 also had IT power and both weather variables. The longest consecutive incomplete interval was 5,205 hours. The usable overlap begins June 12, 2016 and ends August 29, 2025. The 2024 holdout has 96.24% complete coverage before lag and label filtering. Partial 2025 observations enter only the descriptive audit and temperature plot.

| Year | Grid | Target | All signals |
| --- | ---: | ---: | ---: |
| 2015 | 1,245 | 0 | 0 |
| 2016 | 8,784 | 4,704 | 4,699 |
| 2017 | 8,760 | 7,347 | 7,347 |
| 2018 | 8,760 | 4,542 | 3,872 |
| 2019 | 8,760 | 8,584 | 1,600 |
| 2020 | 8,784 | 8,671 | 6,294 |
| 2021 | 8,760 | 8,586 | 5,651 |
| 2022 | 8,760 | 7,645 | 6,461 |
| 2023 | 8,760 | 8,137 | 7,454 |
| 2024 | 8,784 | 8,458 | 8,454 |
| 2025 | 5,765 | 5,612 | 5,611 |

| 2024 | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Complete | 691 | 692 | 720 | 627 | 741 | 720 | 741 | 666 | 717 | 680 | 715 | 744 |
| Grid | 744 | 696 | 744 | 720 | 744 | 720 | 744 | 744 | 720 | 744 | 720 | 744 |
