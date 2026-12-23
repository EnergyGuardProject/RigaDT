# RigaDT data preprocessing pipeline

Builds the Riga Buildings Digital Twin dataset from public sources and keeps it
up to date. `run_pipeline.py` is the single entry point: it downloads the
current data, builds the buildings dataset in a temporary copy of this folder,
adds the new months to the history already published, and updates what the
dashboard copy and the API serve (`../data/DT_data_enriched.json`, air quality
and weather). It changes no dashboard code, and nothing is published unless
every step succeeds. A container runs it on the 20th of each month.

Each step is documented in [docs/](docs/README.md), with inputs, rules and commands.

## Deployment

The pipeline runs in its own container, `riga-dt-pipeline`, which starts itself
with the VM (`restart: unless-stopped`) and runs the update at 03:00 on the 20th
of each month (`scheduler.py`, Europe/Riga time).

```bash
docker compose up -d --build   # build and start
docker compose logs -f         # follow it
```

- **Catch-up.** If the container starts and the last published GeoJSON is older
  than 35 days (it was down on the 20th, or the last update failed), it runs an
  update a minute after starting.
- **Retries.** A failed update is tried again up to 3 times, an hour apart.
- **Files.** The container reads and writes `../data` (what the dashboard copy and
  the API serve), and `output/` (the report and `geojson_backup/`), and reads the two static inputs
  `static/historical_cadastre_lookup.csv` and `static/Heating_2017-2024.csv`.
- **Database login.** The last step stores the GeoJSON in the dashboard's
  PostgreSQL, over the dashboard's Docker network. The login is in
  `data_preprocessing/.env`, which git ignores:

```bash
GEOJSON_DB_HOST=energyguard-frontend-db-1
GEOJSON_DB_PORT=5432
GEOJSON_DB_NAME=energyguard
GEOJSON_DB_USER=...
GEOJSON_DB_PASSWORD=...
```

## Running it by hand

```bash
docker compose run --rm riga-dt-pipeline python run_pipeline.py --dry-run   # build and check, publish nothing
docker compose run --rm riga-dt-pipeline python run_pipeline.py             # update now
```

**Report.** Every run ends with a report: buildings added or changed, new heat months, new air quality months, new weather rows, whether it was published and whether the database was updated, and a `Result:` line (`NEW DATA ADDED` or `NOTHING NEW`). It is printed to the log and saved as `output/last_update_report.txt`.

**Backups and rollback.** Every published GeoJSON is kept in `output/geojson_backup/`
with its timestamp in the name. To roll back, copy the version you want over
`../data/DT_data_enriched.json` and run
`docker compose run --rm riga-dt-pipeline python 07_database/geojson_db.py`.

## Steps

Each step has a page in [docs/](docs/README.md) with its inputs, rules and commands.

| Step | Does |
|---|---|
| [00 Download](docs/00_download.md) | Downloads every input: State Land exports, REA heat data, energy efficiency indicators, new air quality months, weather observations |
| [01 Build the dataset](docs/01_build_dataset.md) | Joins the building geometry with the State Land XML data and keeps the residential buildings on the cadastre allowlist |
| [02 Merge and deduplicate](docs/02_merge_and_dedup.md) | Combines the groups, keeps one feature per cadastre number, fills gaps from the heating CSV |
| [03 Heat consumption](docs/03_enrich_heat.md) | Adds each building's monthly heat series from the REA export |
| [04 Energy class](docs/04_enrich_energy.md) | Adds energy class, reference area, year and renovation; drops buildings without class or area |
| [05 Merge and publish](docs/05_merge_publish.md) | Keeps the heat months already published, checks the result, reports what changed, publishes |
| [06 Air quality and weather](docs/06_air_quality_weather.md) | Adds the new air quality months and weather rows |
| [07 Database](docs/07_database.md) | Stores the published GeoJSON in PostgreSQL |

Steps 01-04 build the buildings dataset; steps 05-07 merge it with the history,
publish it and save it.

## Datasets

| Name | Source |
|------|--------|
| State Land - Textual Data | https://data.gov.lv/dati/dataset/be841486-4af9-4d38-aa14-6502a2ddb517/resource/9fe29b57-07cd-4458-b22c-b0b9f2bc8915/download/building.zip |
| State Land - Geometry Data | https://data.gov.lv/dati/dataset/b28f0eed-73b0-4e44-94e7-b04b11bf0b69/resource/bf88b763-98b8-445d-a51f-b76f45c362c5/download/0001000_kk_shp.zip |
| Heating time series (local) | `static/Heating_2017-2024.csv` |
| Historical cadastre allowlist (local) | `static/historical_cadastre_lookup.csv` |
| Energy efficiency indicators | https://data.gov.lv/api/action/package_search?q=rigas-daudzdzivoklu-maju-apkures-energoefektivitates-raditaji |
| 3D LOD2 | https://data.gov.lv/api/action/package_search?q=rigas-apkaimju-lod2-modeli |
| Riga neighborhoods | https://data.gov.lv/api/action/package_search?q=rigas_apkaimes |

## Precise rules & defaults

**Residential classification** (step 1):
- Text stems searched (case-insensitive) in `BuildingBasicData.BuildingUseKind.BuildingUseKindName` and `BuildingTypeData.BuildingKind.BuildingKindName`: `māja`, `dzīvojam`, `dzīvokļ`.
- Building-kind ID prefixes accepted as residential: `1110`, `112`, `113`.

**Historical allowlist** (step 1):
- File: `static/historical_cadastre_lookup.csv`.
- Accepted header names: `Kadastra Nr.`, `Kadastra Nr`, `KadastraNr`, `CODE` (or first column).
- Cadastre values are normalized (digits only, padded to 14 characters) before comparison.

**Deduplication** (step 2b):
- Strategy: keep-first per `CODE`.

**Energy-class enrichment** (step 4):
- Source: `majas_energoefektivitates_raditaji.zip` (a shapefile), downloaded by step 0.
- Columns used: `cadastrena` (cadastre number), `enef_klase` (energy class), `lietd_plat` (reference area), `ekspl_gads` (manufacture year), `ipatn_silt` (heating indicator), `renovacija` (renovation).
- Renovation: only the four-digit year is kept (e.g. `ALTUM 2022` → `2022`); `""` when missing (not `null`).
- Final quality rule: features missing either `energy_class` or `reference_area_m2` are dropped.

## Field reference (by step)

**Step 1 — fields read from the State Land XML:**
- `BuildingBasicData.BuildingGroundFloors`
- `BuildingBasicData.BuildingUndergroundFloors`
- `BuildingBasicData.BuildingPregCount`
- `BuildingBasicData.BuildingArea`
- `BuildingBasicData.BuildingUseKind.BuildingUseKindName`
- `BuildingTypeData.BuildingKind.BuildingKindId`
- `BuildingTypeData.BuildingKind.BuildingKindName`
- `BuildingOrPremiseGroupExplicationData.TotalArea`
- `BuildingOrPremiseGroupExplicationData.TotalAreaDetails.ExpedientArea`
- `BuildingOrPremiseGroupExplicationData.TotalAreaDetails.ExpedientAreaDetails.FlatTotalAreaDetails.FlatArea`

**Step 1 — fields added to GeoJSON features:**
- Retained geometry fields: `CODE`, `OBJECTCODE`, `PARCELCODE`, `AREA_SCALE`, `GROUP_CODE`
- `building_data` (array of flattened XML records)
- `building_count`, `building_use`, `building_material`, `building_area`
- `building_kind_id`, `building_kind`
- `is_residential`, `residential_match_keyword`, `residential_match_field`
- `building_use_native`, `building_kind_native`, `building_kind_id_native`
- `heavy_light` (light / heavy / mixed)
- `ADDRESS`

**Step 2c — fields filled/updated:**
- `source_csv_file`, `building_data_source` (set to `heating_fallback`)
- `ADDRESS`
- `manufacture_year`
- Values inside `building_data` entries (area, floor count, etc.)

**Step 3 — fields added:**
- `heat_consumption_timeseries` (per-year/per-month consumption keyed by `CODE`, or `None`)

**Step 4 — fields added:**
- `energy_perf_class`, `energy_class`, `reference_area_m2`
- `manufacture_year` (may overwrite step 2c value)
- `heating_indicator`
- `renovation` (year parsed from `renovacija`, e.g. `2022`; `""` if none)

## Notes

- Heat enrichment is deterministic and offline: no live API queries during the pipeline. The REA export is downloaded fresh by step 0 on every run.
