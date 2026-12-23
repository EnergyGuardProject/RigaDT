#!/usr/bin/env python3
"""Step 5a: merge a fresh build into the published GeoJSON and check the result.

Heat months and buildings from earlier runs are kept. prepare() writes to a
temporary folder only; publish.py makes it live.
"""

import json
import math
import sys
from pathlib import Path

from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utils"))

from common import TARGET, load

MIN_RATIO = 0.95
# The State Land geometry is in LKS-92; the map and API need longitude/latitude.
TO_WGS84 = Transformer.from_crs("EPSG:3059", "EPSG:4326", always_xy=True)
# Left over from an older heating-data fallback; meaningless on fresh records.
STALE_FIELDS = ("building_data_source", "source_csv_file")


def to_wgs84(coordinates):
    """Reproject nested GeoJSON coordinates; ones already in degrees are kept."""
    if not isinstance(coordinates[0], (int, float)):
        return [to_wgs84(part) for part in coordinates]
    x, y = coordinates[:2]
    return list(TO_WGS84.transform(x, y)) if abs(x) > 180 or abs(y) > 90 else [x, y]


def without_nan(value):
    """NaN is not valid JSON: browsers reject the whole file."""
    if isinstance(value, dict):
        return {key: without_nan(item) for key, item in value.items()}
    if isinstance(value, list):
        return [without_nan(item) for item in value]
    return "" if isinstance(value, float) and math.isnan(value) else value


def normalize(data: dict) -> dict:
    for feature in data["features"]:
        geometry = feature["geometry"]
        geometry["coordinates"] = to_wgs84(geometry["coordinates"])
        feature["properties"] = without_nan(feature["properties"])
    return data


def validate(data: dict) -> None:
    def points(coordinates):
        if isinstance(coordinates[0], (int, float)):
            yield coordinates
        else:
            for part in coordinates:
                yield from points(part)

    for feature in data["features"]:
        for lon, lat in points(feature["geometry"]["coordinates"]):
            if not (23.5 < lon < 25 and 56.5 < lat < 57.5):
                raise RuntimeError(f"{feature['properties']['CODE']}: geometry is outside Riga")


def merge_series(old, new):
    """Union of months. New values win, except that an empty or zero value never
    erases a recorded one (the pipeline writes 0 for months missing from REA)."""
    merged = dict(old or {})
    for month, value in (new or {}).items():
        if value or not merged.get(month):
            merged[month] = value
    return {month: merged[month] for month in sorted(merged)} or None


def merge(previous: dict, fresh: dict) -> dict:
    """Update previous buildings with fresh values; keep the ones that dropped out."""
    buildings = {f["properties"]["CODE"]: f for f in previous["features"]}
    for feature in fresh["features"]:
        props = feature["properties"]
        old = buildings.get(props["CODE"], {}).get("properties", {})
        series = merge_series(old.get("heat_consumption_timeseries"),
                              props.get("heat_consumption_timeseries"))
        kept = {k: v for k, v in old.items() if k not in STALE_FIELDS}
        feature["properties"] = {**kept, **props, "heat_consumption_timeseries": series}
        buildings[props["CODE"]] = feature
    return {**fresh, "features": list(buildings.values())}


def check(previous: dict, fresh: dict) -> None:
    """Refuse a fresh build that is much smaller than what is already published."""
    def counts(data):
        props = [f["properties"] for f in data["features"]]
        return {
            "buildings": len(props),
            "with heat data": sum(bool(p.get("heat_consumption_timeseries")) for p in props),
            "with address": sum(bool(p.get("ADDRESS")) for p in props),
        }

    before, after = counts(previous), counts(fresh)
    for name, old in before.items():
        print(f"{name}: published {old}, fresh build {after[name]}")
        if after[name] < old * MIN_RATIO:
            raise RuntimeError(f"Fresh build has too few buildings for '{name}'; "
                               "nothing was published")


def prepare(fresh: dict, out: Path) -> None:
    """Merge a fresh build into the published GeoJSON, check it and write it to out."""
    previous = load(TARGET)
    check(previous, fresh)
    fresh_count = len(fresh["features"])
    merged = normalize(merge(previous, fresh))
    validate(merged)
    print(f"Merged: {len(merged['features'])} buildings "
          f"({len(merged['features']) - fresh_count} kept from earlier runs only)")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(merged, ensure_ascii=False, allow_nan=False), encoding="utf-8")
