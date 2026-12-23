"""
Update the Digital Twin's data from the public sources.

    python run_pipeline.py             # update ../data/ and the database copy
    python run_pipeline.py --dry-run   # build and check, publish nothing

Steps:
    00 download all the current inputs
    01-04 build the building dataset (merge, dedup, heat, energy class), in memory
    05 merge with the published dataset, check, report, publish
    06 add air quality months and weather observations
    07 save the GeoJSON to PostgreSQL

The inputs are downloaded to a temporary folder, so files left over from
earlier runs are never reused. Nothing is published unless every step before
publishing succeeded. The run ends with a report of what changed, also saved to
output/last_update_report.txt.
"""

import argparse
import os
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
for folder in ("utils", "00_download", "01_build_dataset", "02_merge_and_dedup", "03_enrich_heat", "04_enrich_energy",
               "05_merge_publish", "06_air_quality_weather", "07_database"):
    sys.path.insert(0, str(ROOT / folder))

from build_residential_dataset import build_dataset
from common import ENERGY_FILE
from download_inputs import download_all
from deduplicate_geojson import deduplicate
from enrich_energy_class import add_energy
from enrich_heat_timeseries import add_heat_series
from geojson_db import save as save_to_database
from heating_data_fallback import fill_from_heating_csv
from merge_history import prepare
from publish import publish
from report import report as compare_with_published
from update_air_weather import update as update_air_weather


def banner(title: str) -> None:
    print(f"\n{'=' * 80}\n{title}\n{'=' * 80}", flush=True)


def log_counts(label: str, data: Dict[str, Any]) -> None:
    props = [f["properties"] for f in data["features"]]
    print(f"[{label}] {len(props)} buildings, "
          f"{sum(bool(p.get('building_data')) for p in props)} with building data, "
          f"{sum(bool(p.get('heat_consumption_timeseries')) for p in props)} with heat data")


def build(inputs: Path) -> Dict[str, Any]:
    """Steps 01-04: the buildings from the downloaded inputs. The heating CSV and
    the cadastre allowlist are static files in static/."""
    static = ROOT / "static"
    banner("Steps 01-04: build the building dataset")
    data = build_dataset(inputs / "0001000_kk_shp", inputs / "building",
                         static / "historical_cadastre_lookup.csv")
    data = deduplicate(data)
    fill_from_heating_csv(data, static / "Heating_2017-2024.csv")
    log_counts("after the heating fallback", data)
    add_heat_series(data, inputs / "rea_all_features.json")
    data = add_energy(data, str(inputs / ENERGY_FILE))
    log_counts("built", data)
    return data


def update(dry_run: bool) -> None:
    """All steps: fresh inputs, build, merge, air and weather, publish."""
    started = time.time()
    with tempfile.TemporaryDirectory(prefix="riga-update-") as temporary:
        inputs, prepared = Path(temporary) / "inputs", Path(temporary) / "publish"

        banner("Step 00: download inputs")
        download_all(inputs)
        fresh = build(inputs)
        banner("Step 05: merge with the published dataset")
        prepare(fresh, prepared / "DT_data_enriched.json")
        banner("Step 06: air quality and weather")
        update_air_weather(inputs, prepared)
        banner("Step 05: compare with the published data")
        changes = compare_with_published(prepared)
        print(changes)

        if dry_run:
            published = "no, dry run (nothing was published)"
        else:
            banner("Step 05: publish")
            backup = publish(prepared)
            published = f"yes, GeoJSON backup output/geojson_backup/{backup}"

    failed = False
    load_dotenv(ROOT / ".env")
    if dry_run:
        database = "not saved (dry run)"
    elif not os.getenv("GEOJSON_DB_HOST"):
        database = "NOT SAVED: GEOJSON_DB_HOST is not set"
        failed = True
    else:
        try:
            banner("Step 07: save the GeoJSON to PostgreSQL")
            database = save_to_database()
            print(database)
        except Exception as error:
            database, failed = f"NOT SAVED: {error}", True

    elapsed = int(time.time() - started)
    report = "\n".join([
        f"UPDATE REPORT  {datetime.now():%Y-%m-%d %H:%M}  (took {elapsed // 60} min {elapsed % 60} s)",
        "=" * 80,
        changes,
        f"Published:    {published}",
        f"PostgreSQL:   {database}",
        "=" * 80,
    ])
    print(f"\n{report}")
    (ROOT / "output").mkdir(exist_ok=True)
    (ROOT / "output" / "last_update_report.txt").write_text(report + "\n", encoding="utf-8")
    if failed:
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Update the Digital Twin's data.")
    parser.add_argument("--dry-run", action="store_true", help="publish nothing")
    update(parser.parse_args().dry_run)


if __name__ == "__main__":
    main()
