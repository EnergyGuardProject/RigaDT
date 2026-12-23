# Step 05: Merge and publish

[← Step 04: Energy class](04_enrich_energy.md) · [Index](README.md) · [Step 06: Air quality and weather →](06_air_quality_weather.md)

Code: [`05_merge_publish/`](../05_merge_publish/)

Combines the fresh build with the published data, checks it and makes it live.

In a full run the merge happens here, then step 06 prepares its files, and only then is everything published together.

## Inputs and outputs

| | |
|---|---|
| **Reads** | The dataset built by steps 01-04 and `../data/DT_data_enriched.json` |
| **Writes** | The new `../data/` files, a timestamped GeoJSON copy in `output/geojson_backup/` |

## What it does

`merge_history.py`:

- Stops if the fresh build has under 95% of the published buildings, heat series or addresses.
- Keeps earlier heat months and buildings. New values win, but `0` or empty never replaces a recorded value.
- Converts coordinates to WGS84, removes `NaN`, and stops if any building is outside Riga.

`report.py`:

- Compares the new files with the published ones, before anything is replaced: buildings added or changed, new and revised heat months, new air quality months and new weather rows.
- Ends with `Result: NEW DATA ADDED` or `Result: NOTHING NEW`. `run_pipeline.py` prints this at the end of the run and saves it as `output/last_update_report.txt`.

`publish.py`:

- Replaces each file in `../data/` with the file of the same name from the prepared folder.
- Keeps a timestamped copy of each published GeoJSON in `output/geojson_backup/`.

## Run it

These are functions that `run_pipeline.py` calls in sequence (`prepare`, `report`, `publish`); they have no command line of their own. To run the whole thing without publishing, use `python run_pipeline.py --dry-run`.

---

[← Step 04: Energy class](04_enrich_energy.md) · [Index](README.md) · [Step 06: Air quality and weather →](06_air_quality_weather.md)
