# Data preprocessing steps

`run_pipeline.py` runs these in order. See the [main README](../README.md) for how to run the whole pipeline.

| Step | Code |
|---|---|
| [Step 00: Download inputs](00_download.md) | [`00_download/`](../00_download/) |
| [Step 01: Build the dataset](01_build_dataset.md) | [`01_build_dataset/`](../01_build_dataset/) |
| [Step 02: Merge and deduplicate](02_merge_and_dedup.md) | [`02_merge_and_dedup/`](../02_merge_and_dedup/) |
| [Step 03: Heat consumption](03_enrich_heat.md) | [`03_enrich_heat/`](../03_enrich_heat/) |
| [Step 04: Energy class](04_enrich_energy.md) | [`04_enrich_energy/`](../04_enrich_energy/) |
| [Step 05: Merge and publish](05_merge_publish.md) | [`05_merge_publish/`](../05_merge_publish/) |
| [Step 06: Air quality and weather](06_air_quality_weather.md) | [`06_air_quality_weather/`](../06_air_quality_weather/) |
| [Step 07: Database](07_database.md) | [`07_database/`](../07_database/) |

[Start with step 00 →](00_download.md)
