# Step 06: Air quality and weather

[← Step 05: Merge and publish](05_merge_publish.md) · [Index](README.md) · [Step 07: Database →](07_database.md)

Code: [`06_air_quality_weather/`](../06_air_quality_weather/)

Adds new air quality months and weather observations.

## Inputs and outputs

| | |
|---|---|
| **Reads** | the air quality and weather files that step 00 downloaded , and the current files in `../data/` |
| **Writes** | New and updated files in a temporary folder, published by step 05 |

## What it does

`update_air_weather.py`:

- Turns each air quality month that step 00 downloaded into daily values with `classify_air_quality.py`.
- Adds the weather observations that step 00 downloaded to each `meteo_data_<station>.csv` and keeps the old ones. The portal holds about one year.

`classify_air_quality.py`:

- Classifies each station's daily average per pollutant from Good to Extremely Poor (thresholds are in the file).
- Writes daily averages per station as `ikmnea-gaisa-dati-YYYY.MM-daily.json`.

## Run it

`run_pipeline.py` calls `update_air_weather.update()`. To classify one downloaded month by hand, from `data_preprocessing/`:

```bash
python 06_air_quality_weather/classify_air_quality.py <ikmnea-gaisa-dati-YYYY.MM.json>
```

The dashboard code in this repository lists its months in `app.js`, which the pipeline does not change.

---

[← Step 05: Merge and publish](05_merge_publish.md) · [Index](README.md) · [Step 07: Database →](07_database.md)
