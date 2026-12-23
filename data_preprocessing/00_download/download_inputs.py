#!/usr/bin/env python3
"""Step 0: download every input the update needs.

State Land exports, REA heat data, energy efficiency indicators, the air quality
months newer than the ones in ../data, and the weather observations.

Call download_all(folder) with an empty folder.
"""

import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utils"))

from common import DATA, ENERGY_FILE, ENERGY_URL, download
from download_rea_all_features import download_rea

PORTAL = "https://data.gov.lv/dati/dataset/"
# Geometry (shapefiles) and textual (XML) State Land exports.
GEOMETRY_URL = PORTAL + (
    "b28f0eed-73b0-4e44-94e7-b04b11bf0b69/resource/"
    "bf88b763-98b8-445d-a51f-b76f45c362c5/download/0001000_kk_shp.zip"
)
TEXT_URL = PORTAL + (
    "be841486-4af9-4d38-aa14-6502a2ddb517/resource/"
    "9fe29b57-07cd-4458-b22c-b0b9f2bc8915/download/building.zip"
)
API = PORTAL.replace("dataset/", "api/3/action/")
# Hourly AVG/MIN/MAX weather observations; the portal keeps about one year.
WEATHER_RESOURCE = "ecc62e27-2071-483c-bca9-5e53d979faa8"


def api(action: str, **params) -> dict:
    response = requests.get(API + action, params=params, timeout=300)
    response.raise_for_status()
    return response.json()["result"]


def download_air_quality(out: Path) -> None:
    """Months newer than the latest one in ../data, to <out>/air_quality/."""
    pattern = re.compile(r"ikmnea-gaisa-dati-(\d{4}\.\d{2})")
    latest = max(pattern.search(p.name).group(1)
                 for p in DATA.glob("ikmnea-gaisa-dati-*-daily.json"))
    folder = out / "air_quality"
    folder.mkdir(parents=True, exist_ok=True)
    added = 0
    for resource in api("package_show", id="ikmenesa-gaisa-kvalitate")["resources"]:
        name = resource["url"].rsplit("/", 1)[-1]
        match = re.fullmatch(r"ikmnea-gaisa-dati-(\d{4}\.\d{2})\.json", name)
        if match and match.group(1) > latest:
            download(resource["url"], folder / name)
            added += 1
    print(f"Air quality: {added} new month(s) after {latest}")


def download_weather(out: Path) -> None:
    """All portal observations of each station we hold, to <out>/weather/."""
    folder = out / "weather"
    folder.mkdir(parents=True, exist_ok=True)
    for path in sorted(DATA.glob("meteo_data_*.csv")):
        station = path.stem.removeprefix("meteo_data_")
        records, offset = [], 0
        while True:
            page = api("datastore_search", resource_id=WEATHER_RESOURCE,
                       filters=json.dumps({"STATION_ID": station}),
                       sort="_id", limit=32000, offset=offset)["records"]
            if not page:
                break
            offset += len(page)
            records.extend(page)
        if not records:
            raise RuntimeError(f"No weather observations returned for {station}")
        (folder / f"{station}.json").write_text(json.dumps(records), encoding="utf-8")
        print(f"Weather {station}: {len(records)} observations")


def download_all(data: Path) -> None:
    data.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="riga-download-") as temporary:
        archive_path = Path(temporary) / "geometry.zip"
        download(GEOMETRY_URL, archive_path)
        with zipfile.ZipFile(archive_path) as archive:
            archive.extractall(data / "0001000_kk_shp")

        # The textual export covers all of Latvia; only Riga (0001000) is needed.
        archive_path = Path(temporary) / "text.zip"
        download(TEXT_URL, archive_path)
        with zipfile.ZipFile(archive_path) as archive:
            riga = [n for n in archive.namelist()
                    if "0001000_" in n and n.lower().endswith(".xml")]
            if not riga:
                raise RuntimeError("No Riga XML files in the textual export")
            for name in riga:
                parts = Path(name).parts
                folder = next(p for p in parts if p.startswith("0001000_"))
                folder = Path(folder).stem
                out = data / "building" / "Building" / folder / parts[-1]
                out.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(name) as source, out.open("wb") as handle:
                    shutil.copyfileobj(source, handle)

    download_rea(data / "rea_all_features.json")

    download(ENERGY_URL, data / ENERGY_FILE)
    download_air_quality(data)
    download_weather(data)

