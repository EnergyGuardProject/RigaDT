"""
Step 4: add the energy efficiency indicators to each building.

Reads majas_energoefektivitates_raditaji.zip (a shapefile; step 0 downloads it)
and matches its rows to the buildings by cadastre number. Buildings without an
energy class or reference area are dropped from the result.
"""

import io
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any, Dict, List
from urllib.request import Request, urlopen

import shapefile  # pyshp

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utils"))

from common import normalize_cadastre, parse_float, parse_int

# Columns of the shapefile's attribute table. Its .cpg file says ISO-8859-13.
CADASTRE, ENERGY_CLASS, AREA = "cadastrena", "enef_klase", "lietd_plat"
YEAR, HEATING, RENOVATION = "ekspl_gads", "ipatn_silt", "renovacija"


def load_rows(source: str) -> List[Dict[str, Any]]:
    """Rows of the shapefile in the zip, from a local file or a URL."""
    if source.lower().startswith(("http://", "https://")):
        request = Request(source, headers={"User-Agent": "EGuard-ETL/1.0"})
        with urlopen(request, timeout=60) as response:
            raw = response.read()
    else:
        raw = Path(source).read_bytes()

    with tempfile.TemporaryDirectory() as folder:
        zipfile.ZipFile(io.BytesIO(raw)).extractall(folder)
        reader = shapefile.Reader(str(next(Path(folder).glob("*.shp"))), encoding="iso-8859-13")
        names = [field[0] for field in reader.fields[1:]]
        rows = [dict(zip(names, record)) for record in reader.iterRecords()]
        reader.close()
    return rows


def renovation_year(value: Any) -> Any:
    """The four-digit year in the text (e.g. 'ALTUM 2022' -> 2022), or ''."""
    match = re.search(r"\b(\d{4})\b", str(value or "").strip())
    return int(match.group(1)) if match else ""


def build_lookup(rows: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Cadastre number -> indicators. A cell can hold several numbers; the first
    non-empty value seen for a number is kept."""
    lookup: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        energy_class = str(row.get(ENERGY_CLASS) or "").strip() or None
        record = {
            "energy_perf_class": energy_class,
            "energy_class": energy_class,
            "reference_area_m2": parse_float(row.get(AREA)),
            "manufacture_year": parse_int(row.get(YEAR)),
            "heating_indicator": parse_float(row.get(HEATING)),
            "renovation": renovation_year(row.get(RENOVATION)),
        }
        for part in re.split(r"[|;,\s]+", str(row.get(CADASTRE) or "").strip()):
            cadastre = normalize_cadastre(part)
            if not cadastre:
                continue
            known = lookup.setdefault(cadastre, record.copy())
            for key, value in record.items():
                if known[key] in (None, "") and value not in (None, ""):
                    known[key] = value
    return lookup


def empty_to_null(value: Any) -> Any:
    if isinstance(value, str):
        return None if value.strip() == "" else value
    if isinstance(value, list):
        return [empty_to_null(item) for item in value]
    if isinstance(value, dict):
        return {key: empty_to_null(item) for key, item in value.items()}
    return value


def add_energy(data: Dict[str, Any], source: str, cadastre_field: str = "CODE") -> Dict[str, Any]:
    """The collection with the indicators added, without the buildings that lack energy class or area."""
    print(f"Reading {source}")
    lookup = build_lookup(load_rows(source))
    print(f"Indicators for {len(lookup)} cadastre numbers")

    features = data["features"]
    kept, matched = [], 0
    for feature in features:
        props = feature.setdefault("properties", {})
        found = lookup.get(normalize_cadastre(props.get(cadastre_field)))
        matched += found is not None
        props.update(found or {
            "energy_perf_class": None, "energy_class": None, "reference_area_m2": None,
            "manufacture_year": None, "heating_indicator": None, "renovation": "",
        })
        renovation = props["renovation"]
        feature["properties"] = empty_to_null(props)
        # Renovation intentionally uses an empty string for missing values.
        feature["properties"]["renovation"] = renovation
        if feature["properties"]["energy_class"] and feature["properties"]["reference_area_m2"] is not None:
            kept.append(feature)

    print(f"Matched {matched} of {len(features)} buildings; "
          f"removed {len(features) - len(kept)} without energy class or reference area; "
          f"{len(kept)} remain")
    return {**data, "features": kept}
