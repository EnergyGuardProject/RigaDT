"""
Step 1: merge the State Land building data into the building geometries.

For each building shapefile of the geometry export, keeps the residential
buildings on the historical allowlist and attaches their building data from the
State Land XML files. Returns all groups as one GeoJSON FeatureCollection.
"""

import csv
import fnmatch
import json
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import geopandas as gpd
import pandas as pd
from tqdm import tqdm

from building_xml import read_buildings
from material_classifier import classify_building_materials

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utils"))

from common import normalize_cadastre


def building_folders(building_folder: str) -> List[Path]:
    """The XML folders of the State Land textual export."""
    root = Path(building_folder) / "Building"
    if not root.exists():
        raise FileNotFoundError(f"Building folder not found: {root}")
    return sorted(d for d in root.iterdir() if d.is_dir() and d.name != "0000000")


def read_building_folder(folder: Path, cadastre_column: str) -> pd.DataFrame:
    """The folder's buildings as a table of text columns; rows without a cadastre number are left out."""
    records = read_buildings(folder)
    df = pd.DataFrame(records, columns=sorted({key for record in records for key in record}), dtype=str)
    return df[df[cadastre_column].notna()] if cadastre_column in df.columns else df.iloc[0:0]


def load_historical_cadastres(csv_path: str) -> Tuple[Set[str], Dict[str, str]]:
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Historical cadastre CSV not found: {csv_path}")

    allowed: Set[str] = set()
    addresses: Dict[str, str] = {}
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        sample = f.read(4096)
        f.seek(0)
        dialect = csv.Sniffer().sniff(sample, delimiters=',;\t')
        reader = csv.DictReader(f, dialect=dialect)
        if not reader.fieldnames:
            raise ValueError(f"Historical cadastre CSV has no headers: {csv_path}")

        candidates = ['Kadastra Nr.', 'Kadastra Nr', 'KadastraNr', 'CODE', reader.fieldnames[0]]
        cadastre_column = next((c for c in candidates if c in reader.fieldnames), None)
        if cadastre_column is None:
            raise ValueError(
                f"Could not find cadastre column in {csv_path}; headers={reader.fieldnames}"
            )
        address_column = next(
            (c for c in reader.fieldnames if c.lower() in {'address', 'adrese'}),
            None,
        )

        for row in reader:
            cad = normalize_cadastre(row.get(cadastre_column))
            if cad:
                allowed.add(cad)
                address = (row.get(address_column) or '').strip() if address_column else ''
                if address:
                    addresses[cad] = address

    if not allowed:
        raise ValueError(f"Historical cadastre CSV is empty or has no valid cadastre values: {csv_path}")

    return allowed, addresses


def build_cadastre_database(
    folders: List[Path],
    allowed_cadastres: Optional[Set[str]] = None,
) -> Dict[str, Dict[str, Any]]:
    """Build a database of cadastre numbers from the XML folders."""
    cadastre_db = {}
    cadastre_column = 'BuildingBasicData.BuildingCadastreNr'
    filtered_by_historical = 0
    
    # Keywords to filter columns
    keywords = [
        'ExpedientArea',
        'TotalArea',
        'BuildingGroundFloors',
        'BuildingUndergroundFloors',
        'BuildingPregCount',
        'MaterialKindName',
        'FlatArea',
        'BuildingUseKindName',
        'BuildingKindName',
    'BuildingKindId'
    ]
    
    # Minimal residential keywords/prefixes based on dataset scan
    residential_text_stems = ['māja', 'dzīvojam', 'dzīvokļ']  # Added dzīvokļ to catch dzīvokļu/dzīvokļa (apartments)
    residential_id_prefixes = ['1110', '112', '113']  # Added 113 for social housing
    
    print("Building cadastre database from the XML files...")
    for folder in tqdm(folders, desc="Reading XML folders"):
        print(f"  Processing: {folder}")
        df = read_building_folder(folder, cadastre_column)
        
        if df.empty:
            print("    → No data found (missing cadastre column or empty)")
            continue
        
        print(f"    → Found {len(df)} rows with cadastre numbers")
        
        # Process each row
        rows_added = 0
        for _, row in df.iterrows():
            cadastre_nr = normalize_cadastre(row[cadastre_column])
            
            # Skip if cadastre number is empty or invalid
            if not cadastre_nr:
                continue

            if allowed_cadastres and cadastre_nr not in allowed_cadastres:
                filtered_by_historical += 1
                continue
            
            # Convert row to dictionary
            row_dict = row.to_dict()
            
            # Check if this is a residential building FIRST
            is_residential = False
            match_keyword = None
            match_field = None
            building_use = str(row_dict.get('BuildingBasicData.BuildingUseKind.BuildingUseKindName', '')).lower()
            building_kind = str(row_dict.get('BuildingTypeData.BuildingKind.BuildingKindName', '')).lower()
            building_kind_id = str(row_dict.get('BuildingTypeData.BuildingKind.BuildingKindId', ''))

            # Check text stems
            for stem in residential_text_stems:
                if stem in building_use:
                    is_residential = True
                    match_keyword = stem
                    match_field = 'BuildingUseKindName'
                    break
                if stem in building_kind:
                    is_residential = True
                    match_keyword = stem
                    match_field = 'BuildingKindName'
                    break
            # Check ID prefixes if not already matched
            if not is_residential and building_kind_id:
                for pref in residential_id_prefixes:
                    if building_kind_id.startswith(pref):
                        is_residential = True
                        match_keyword = pref
                        match_field = 'BuildingKindId'
                        break
            
            # Only process residential buildings
            if not is_residential:
                continue
            
            # Filter columns by keywords (match against the stem - last part after the last dot)
            filtered_dict = {}
            for k, v in row_dict.items():
                if pd.notna(v):
                    # Extract the stem (last part after the last dot)
                    stem = k.split('.')[-1] if '.' in k else k
                    # Check if stem exactly matches any keyword
                    if stem in keywords or any(
                        marker in k.lower() for marker in ('address', 'adrese')
                    ):
                        filtered_dict[k] = v
            
            # Store the residential building (even if no matching keyword fields)
            # This ensures we capture ALL residential buildings
            if cadastre_nr not in cadastre_db:
                cadastre_db[cadastre_nr] = []
                rows_added += 1
            
            # Always include residential markers and native fields
            filtered_dict['_is_residential'] = True
            filtered_dict['_residential_match_keyword'] = match_keyword or ''
            filtered_dict['_residential_match_field'] = match_field or ''
            filtered_dict['_building_use_native'] = row_dict.get('BuildingBasicData.BuildingUseKind.BuildingUseKindName', '')
            filtered_dict['_building_kind_native'] = row_dict.get('BuildingTypeData.BuildingKind.BuildingKindName', '')
            filtered_dict['_building_kind_id_native'] = row_dict.get('BuildingTypeData.BuildingKind.BuildingKindId', '')

            cadastre_db[cadastre_nr].append(filtered_dict if filtered_dict else {'_is_residential': True})
        
        print(f"    → Added {rows_added} new cadastre numbers to database")
    
    print(f"Database complete: {len(cadastre_db)} unique cadastre numbers")
    if allowed_cadastres:
        print(f"  Filtered by historical lookup before database build: {filtered_by_historical}")
    return cadastre_db


def feature_code(properties: Dict[str, Any]) -> Optional[str]:
    """The cadastre number of a feature's properties, if it has one."""
    return next((properties[name] for name in ('CODE', 'OBJECTCODE') if properties.get(name)), None)


def merge_building_data(features: List[Dict[str, Any]], cadastre_db: Dict[str, Dict[str, Any]],
                        address_lookup: Dict[str, str]) -> List[Dict[str, Any]]:
    """Add building data to the (already allowlisted) features, based on cadastre numbers."""
    matched = 0
    not_matched = 0
    merged_features = []

    for feature in features:
        properties = feature.get('properties', {})

        code = feature_code(properties)
        if not code:
            not_matched += 1
            continue

        # Format cadastre number to match CSV format
        code_str = str(code).strip()
        code_norm = normalize_cadastre(code_str)

        # Preserve leading zeros for area codes
        building_data = cadastre_db.get(code_str) or cadastre_db.get(code_str.zfill(14))

        if building_data:
            matched += 1
            # Add building data to feature properties
            properties['building_data'] = building_data
            properties['ADDRESS'] = address_lookup.get(code_norm, '')

            # Flatten some key fields to top level for easier access
            first_building = building_data[0]
            properties['building_count'] = len(building_data)

            # Try to find relevant fields from the filtered data
            material_kind_name = None

            for key in first_building.keys():
                if (
                    'address' in key.lower() or 'adrese' in key.lower()
                ) and first_building.get(key):
                    properties['ADDRESS'] = first_building.get(key)
                if 'MaterialKindName' in key:
                    material_kind_name = first_building.get(key, '')
                    properties['building_material'] = material_kind_name
                if 'BuildingUseKindName' in key:
                    properties['building_use'] = first_building.get(key, '')
                if 'BuildingKindName' in key:
                    properties['building_kind'] = first_building.get(key, '')
                if 'BuildingKindId' in key:
                    properties['building_kind_id'] = first_building.get(key, '')
                if 'Area' in key and 'building_area' not in properties:
                    properties['building_area'] = first_building.get(key, '')

            # Preserve native classification fields and match details
            properties['is_residential'] = bool(first_building.get('_is_residential', True))
            properties['residential_match_keyword'] = first_building.get('_residential_match_keyword', '')
            properties['residential_match_field'] = first_building.get('_residential_match_field', '')
            properties['building_use_native'] = first_building.get('_building_use_native', '')
            properties['building_kind_native'] = first_building.get('_building_kind_native', '')
            properties['building_kind_id_native'] = first_building.get('_building_kind_id_native', '')

            # Classify material and add heavy_light classification
            if material_kind_name:
                overall = classify_building_materials(material_kind_name)[0]
                properties['heavy_light'] = overall.value
            else:
                properties['heavy_light'] = 'unknown'
        else:
            not_matched += 1

        merged_features.append(feature)

    print(f"  {matched} matched, {not_matched} not matched")
    return merged_features


def read_geometries(shapefile_base: str, allowed_cadastres: Set[str]) -> List[Tuple[str, Dict[str, Any]]]:
    """(group, GeoJSON) of each building shapefile, in a fixed order. Only the
    buildings on the allowlist are converted; the export holds ~100,000."""
    found = []
    for path in Path(shapefile_base).rglob("KKBuilding.shp"):
        name = f"merged_{path.parent.name}_KKBuilding.geojson"
        if fnmatch.fnmatch(name, "merged_ExportCadGroup_*_KKBuilding.geojson"):
            found.append((name, path))
    if not found:
        raise FileNotFoundError(f"No KKBuilding shapefiles in {shapefile_base}")

    geometries = []
    with tempfile.TemporaryDirectory() as folder:
        for name, path in tqdm(sorted(found), desc="Reading shapefiles"):
            converted = Path(folder) / "converted.geojson"
            table = gpd.read_file(path)
            codes = [feature_code(row) for row in table.drop(columns="geometry").to_dict("records")]
            listed = [bool(code) and normalize_cadastre(str(code).strip()) in allowed_cadastres
                      for code in codes]
            table[listed].to_file(converted, driver="GeoJSON")
            geometries.append((name, json.loads(converted.read_text(encoding="utf-8"))))
    return geometries


def build_dataset(shapefile_base: str, building_base: str, allowlist_csv: str) -> Dict[str, Any]:
    """All residential buildings on the allowlist, with their State Land data."""
    allowed_cadastres, address_lookup = load_historical_cadastres(allowlist_csv)
    print(f"Loaded historical cadastre allowlist: {len(allowed_cadastres)} codes")
    print(f"Loaded addresses: {len(address_lookup)}")

    cadastre_db = build_cadastre_database(building_folders(building_base),
                                          allowed_cadastres=allowed_cadastres)

    features: List[Dict[str, Any]] = []
    geometries = read_geometries(shapefile_base, allowed_cadastres)
    for name, geojson in geometries:
        print(f"Merging {name}")
        features.extend(merge_building_data(geojson.get("features", []), cadastre_db, address_lookup))
    print(f"{len(features)} buildings from {len(geometries)} shapefiles")
    return {"type": "FeatureCollection", "name": "Merged_Residential_Buildings",
            "features": features}
