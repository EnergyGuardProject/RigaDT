# Step 07: Database

[← Step 06: Air quality and weather](06_air_quality_weather.md) · [Index](README.md)

Code: [`07_database/`](../07_database/)

Stores the published buildings GeoJSON in PostgreSQL.

## Inputs and outputs

| | |
|---|---|
| **Reads** | `../data/DT_data_enriched.json` |
| **Writes** | `public.riga_dt_geojson` in the dashboard database |

## What it does

- Keeps one row (`saved_at`, `features`, `data`), replaced in a single transaction.
- Connects with `psycopg2` over the dashboard's Docker network, using `GEOJSON_DB_HOST`, `GEOJSON_DB_PORT`, `GEOJSON_DB_NAME`, `GEOJSON_DB_USER` and `GEOJSON_DB_PASSWORD` from `data_preprocessing/.env` (see the README).
- Without `GEOJSON_DB_HOST`, the full run reports `NOT SAVED` and exits with an error, after publishing the files.

## Run it on its own

The database host resolves only on the dashboard's Docker network, so run it in the container.

```bash
docker compose run --rm riga-dt-pipeline python 07_database/geojson_db.py              # store ../data/DT_data_enriched.json
docker compose run --rm riga-dt-pipeline python 07_database/geojson_db.py other.json   # store another file
```

The pipeline only stores the file. Reading it back is left to the dashboard.

Air quality and weather are not stored in the database.

---

[← Step 06: Air quality and weather](06_air_quality_weather.md) · [Index](README.md)
