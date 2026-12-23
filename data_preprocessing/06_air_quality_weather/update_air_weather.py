"""Step 6: add the downloaded air quality months and weather observations.

Reads what step 0 downloaded and writes the new and updated files to a prepared
folder; publish.py makes them live.
"""

import csv
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utils"))

from classify_air_quality import classify_file
from common import DATA

WEATHER_FIELDS = ["_id", "STATION_ID", "ABBREVIATION", "DATETIME", "VALUE"]


def update_air_quality(inputs: Path, out: Path) -> None:
    """Classify each downloaded month into a daily file."""
    raw_files = sorted((inputs / "air_quality").glob("ikmnea-gaisa-dati-*.json"))
    for raw in raw_files:
        classify_file(raw, out / f"{raw.stem}-daily.json")
    print(f"Air quality: {len(raw_files)} new month(s)")


def update_weather(inputs: Path, out: Path) -> None:
    """Append the downloaded observations to each station file; new values win."""
    for path in sorted(DATA.glob("meteo_data_*.csv")):
        station = path.stem.removeprefix("meteo_data_")
        with path.open(encoding="utf-8-sig", newline="") as handle:
            rows = {(r["ABBREVIATION"], r["DATETIME"]): r for r in csv.DictReader(handle)}
        before = len(rows)
        records = json.loads((inputs / "weather" / f"{station}.json").read_text(encoding="utf-8"))
        rows.update({(r["ABBREVIATION"], r["DATETIME"]): r for r in records})
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, WEATHER_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(sorted(rows.values(),
                                key=lambda r: (r["DATETIME"], r["ABBREVIATION"])))
        (out / path.name).write_bytes(buffer.getvalue().encode("utf-8"))
        print(f"Weather {station}: {len(rows) - before} new rows, "
              f"latest {max(key[1] for key in rows)}")


def update(inputs: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    update_air_quality(inputs, out)
    update_weather(inputs, out)
