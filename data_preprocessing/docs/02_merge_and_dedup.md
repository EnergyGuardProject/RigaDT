# Step 02: Merge and deduplicate

[← Step 01: Build the dataset](01_build_dataset.md) · [Index](README.md) · [Step 03: Heat consumption →](03_enrich_heat.md)

Code: [`02_merge_and_dedup/`](../02_merge_and_dedup/)

Keeps one record per cadastre number and fills gaps from the heating CSV.

## Inputs and outputs

| | |
|---|---|
| **Reads** | The step 01 buildings and `static/Heating_2017-2024.csv` |
| **Returns** | The deduplicated buildings, in memory |

## What it does

| Script | Does |
|---|---|
| `deduplicate_geojson.py` | Keeps the first record for each `CODE` |
| `heating_data_fallback.py` | Fills attributes from the heating CSV, only for buildings with none |

## Running it

This step has no command of its own: `run_pipeline.py` calls it in memory and passes the result to the next step. Nothing is written between steps 01 and 04; the only file is the finished dataset that step 05 reads.

---

[← Step 01: Build the dataset](01_build_dataset.md) · [Index](README.md) · [Step 03: Heat consumption →](03_enrich_heat.md)
