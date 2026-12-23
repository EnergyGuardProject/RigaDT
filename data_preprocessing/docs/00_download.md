# Step 00: Download inputs

[Index](README.md) · [Step 01: Build the dataset →](01_build_dataset.md)

Code: [`00_download/`](../00_download/)

Downloads every input the update needs. The later steps download nothing.

## Inputs and outputs

| | |
|---|---|
| **Reads** | data.gov.lv (State Land data, energy efficiency indicators, air quality, weather), the GeoRiga REA service, and the latest air quality month and station list already in `../data/` |
| **Writes** | `<out>/0001000_kk_shp/`, `<out>/building/Building/`, `<out>/rea_all_features.json`, `<out>/majas_energoefektivitates_raditaji.zip`, `<out>/air_quality/`, `<out>/weather/` |

## What it does

- Downloads the Riga geometry (shapefiles).
- Downloads the textual export, which covers all of Latvia, and extracts only the Riga (`0001000`) XML files.
- Downloads all heat records with `00_download/download_rea_all_features.py`.
- Downloads the energy efficiency indicators (used by step 04).
- Downloads the air quality months newer than the latest one in `../data/` (used by step 06).
- Downloads all weather observations of each station we hold, from the portal (used by step 06).
- Stops with an error if a download fails or no Riga XML files are found.

## Run it

`run_pipeline.py` calls `download_all()` into a fresh temporary folder, so there is no command line of its own. The air quality and weather downloads read `../data/` to know what is already there. The heating CSV and cadastre allowlist are static files and are not downloaded.

---

[Index](README.md) · [Step 01: Build the dataset →](01_build_dataset.md)
