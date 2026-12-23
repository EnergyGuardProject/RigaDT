# Step 03: Heat consumption

[← Step 02: Merge and deduplicate](02_merge_and_dedup.md) · [Index](README.md) · [Step 04: Energy class →](04_enrich_energy.md)

Code: [`03_enrich_heat/`](../03_enrich_heat/)

Adds each building's monthly heat consumption.

## Inputs and outputs

| | |
|---|---|
| **Reads** | The step 02 buildings and the REA export downloaded by step 00 |
| **Returns** | The buildings with `heat_consumption_timeseries`, in memory |

## What it does

- Matches buildings by cadastre number, using the REA export. Buildings REA has no series for get `null`.
- Adds `heat_consumption_timeseries`, in MWh, keyed by `YYYY-MM`.
- Writes `0` for months missing from past years.
- Makes no API calls.

## Running it

This step has no command of its own: `run_pipeline.py` calls it in memory and passes the result to the next step. Nothing is written between steps 01 and 04; the only file is the finished dataset that step 05 reads.

---

[← Step 02: Merge and deduplicate](02_merge_and_dedup.md) · [Index](README.md) · [Step 04: Energy class →](04_enrich_energy.md)
