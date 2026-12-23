# Step 04: Energy class

[← Step 03: Heat consumption](03_enrich_heat.md) · [Index](README.md) · [Step 05: Merge and publish →](05_merge_publish.md)

Code: [`04_enrich_energy/`](../04_enrich_energy/)

Adds energy performance data and drops buildings without it.

## Inputs and outputs

| | |
|---|---|
| **Reads** | The step 03 buildings and Riga's energy efficiency indicators (downloaded by step 00) |
| **Returns** | The finished building dataset, in memory. `run_pipeline.py` writes it once, to a temporary file for step 05 |

## What it does

- Adds `energy_class`, `reference_area_m2`, `manufacture_year`, `heating_indicator` and `renovation`.
- Reads the indicators from the downloaded zip (a shapefile) or from a URL.
- **Removes** buildings that lack an energy class or a reference area.

## Running it

This step has no command of its own: `run_pipeline.py` calls it in memory and passes the result to the next step. Nothing is written between steps 01 and 04; the only file is the finished dataset that step 05 reads.

---

[← Step 03: Heat consumption](03_enrich_heat.md) · [Index](README.md) · [Step 05: Merge and publish →](05_merge_publish.md)
