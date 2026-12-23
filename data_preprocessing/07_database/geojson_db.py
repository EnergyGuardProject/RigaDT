#!/usr/bin/env python3
"""Step 7: store the published GeoJSON in PostgreSQL.

The table holds one row, the latest file; each save replaces it, in one
transaction. Earlier versions are kept as files in output/geojson_backup/. The login
comes from the environment (the container's .env, or data_preprocessing/.env):

    GEOJSON_DB_HOST=energyguard-frontend-db-1
    GEOJSON_DB_PORT=5432
    GEOJSON_DB_NAME=energyguard
    GEOJSON_DB_USER=...
    GEOJSON_DB_PASSWORD=...

    python 07_database/geojson_db.py [file]      # default: ../data/DT_data_enriched.json
"""

import argparse
import json
import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent  # data_preprocessing/
DEFAULT_FILE = ROOT.parent / "data" / "DT_data_enriched.json"
TABLE = "public.riga_dt_geojson"
load_dotenv(ROOT / ".env")


def save(path: Path = DEFAULT_FILE) -> str:
    """Replace the stored GeoJSON with the file, unchanged."""
    if not os.getenv("GEOJSON_DB_HOST"):
        raise SystemExit("GEOJSON_DB_HOST is not set")
    text = Path(path).read_text(encoding="utf-8")
    features = len(json.loads(text)["features"])

    connection = psycopg2.connect(
        host=os.environ["GEOJSON_DB_HOST"], port=os.getenv("GEOJSON_DB_PORT", "5432"),
        dbname=os.environ["GEOJSON_DB_NAME"], user=os.environ["GEOJSON_DB_USER"],
        password=os.environ["GEOJSON_DB_PASSWORD"], connect_timeout=30,
    )
    try:
        # One transaction: readers see the old row until the new one is committed.
        with connection, connection.cursor() as cursor:
            cursor.execute(f"CREATE TABLE IF NOT EXISTS {TABLE} ("
                           " saved_at timestamptz NOT NULL DEFAULT now(),"
                           " features integer NOT NULL,"
                           " data json NOT NULL)")
            cursor.execute(f"DELETE FROM {TABLE}")
            # "json", not "jsonb": the text is kept exactly as written.
            cursor.execute(
                f"INSERT INTO {TABLE} (features, data) VALUES (%s, %s) "
                "RETURNING to_char(saved_at AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS \"UTC\"')",
                (features, text))
            saved_at = cursor.fetchone()[0]
    finally:
        connection.close()
    return f"Saved to PostgreSQL: {features} features, {saved_at}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", type=Path, nargs="?", default=DEFAULT_FILE)
    print(save(parser.parse_args().file))


if __name__ == "__main__":
    main()
