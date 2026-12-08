# Operating data

The episode loader reads four tables. Timestamps use US Central operating time and include a UTC key. March 9, 2025 has 23 hours and is excluded from the 24-hour sample.

| File | Contents and provenance |
|---|---|
| `wind_hourly.parquet` | Resource-level hourly mean SCED wind availability (high sustained limit), output and base point. [ERCOT SCED disclosure](https://www.ercot.com/mp/data-products/data-product-details?id=NP3-965-ER). |
| `prices_hourly.parquet` | West Hub day-ahead and real-time prices. ERCOT [day-ahead](https://www.ercot.com/mp/data-products/data-product-details?id=np4-180-er) and [real-time](https://www.ercot.com/mp/data-products/data-product-details?id=NP6-785-ER) prices. |
| `forecast_hourly.parquet` | Resource COP availability and disclosed DAM awards. The episode loader checks interval coverage; the published perfect-foresight runs use realized wind. |
| `resources.csv` | Resource and site identifiers, HSL quantiles and coverage. The 99.5th percentile supplies the nameplate proxy. |

[Original data preparation](../../archive/code/scripts/02_build_dataset.py)
