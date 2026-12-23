"""
Enrich GeoJSON features with the REA heat consumption series.

Reads the REA export (rea_all_features.json, downloaded by step 0) and gives each
building the monthly series of its cadastre number, or None when REA has none.
Months missing from past years are filled with 0. No API queries are made.
"""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utils"))

from common import normalize_cadastre

SUMMER_MONTHS = tuple(range(5, 11))
NON_SUMMER_MONTHS = (1, 2, 3, 4, 11, 12)
CURRENT_YEAR = datetime.now(timezone.utc).year
YEAR_MONTH_RE = re.compile(r"^(\d{4})-(\d{2})$")


def load_rea_series(path: Path) -> Dict[str, Dict[str, Any]]:
    """cadastre -> monthly series, from the REA export."""
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    features = data.get("features", []) if isinstance(data, dict) else data

    series: Dict[str, Dict[str, Any]] = {}
    for feature in features:
        attrs = feature.get("attributes") or {}
        cadastre = normalize_cadastre(
            attrs.get("cadastrename") or attrs.get("cadastrena") or attrs.get("CODE")
        )
        values = attrs.get("values_json")
        if isinstance(values, str):
            try:
                values = json.loads(values)
            except json.JSONDecodeError:
                values = None
        if cadastre and isinstance(values, dict) and values:
            series[cadastre] = fill_missing_months(values)
    print(f"Loaded heat series for {len(series)} cadastres from {path}")
    return series


def fill_missing_months(timeseries: Dict[str, Any]) -> Dict[str, Any]:
    """Fill missing months with 0 for past years only; never fill current/future years."""
    normalized = {str(key).strip(): value for key, value in timeseries.items()}
    years = {int(m.group(1)) for key in normalized if (m := YEAR_MONTH_RE.match(key))}

    for year in years:
        if year >= CURRENT_YEAR:
            continue
        for month in SUMMER_MONTHS + NON_SUMMER_MONTHS:
            normalized.setdefault(f"{year}-{month:02d}", 0)

    return {key: normalized[key] for key in sorted(normalized)}


def add_heat_series(data: Dict[str, Any], rea_json: Path, cadastre_field: str = "CODE") -> None:
    """Give each building the heat series of its cadastre number (None if REA has none), in place."""
    series = load_rea_series(rea_json)
    features = data["features"]
    found = 0
    for feature in features:
        props = feature.setdefault("properties", {})
        timeseries = series.get(normalize_cadastre(props.get(cadastre_field)))
        props["heat_consumption_timeseries"] = timeseries
        found += timeseries is not None
    print(f"Heat series: {found} of {len(features)} buildings have data")
