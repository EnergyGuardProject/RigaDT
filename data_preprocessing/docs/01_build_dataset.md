# Step 01: Build the dataset

[← Step 00: Download inputs](00_download.md) · [Index](README.md) · [Step 02: Merge and deduplicate →](02_merge_and_dedup.md)

Code: [`01_build_dataset/`](../01_build_dataset/)

Joins building footprints with cadastre attributes and keeps residential buildings.

## Inputs and outputs

| | |
|---|---|
| **Reads** | The State Land shapefiles and XML downloaded by step 00, and `static/historical_cadastre_lookup.csv` |
| **Returns** | All residential buildings as one GeoJSON collection, in memory |

## What it does

- Reads each building from the XML (`building_xml.py`), flattening the nested XML into dotted names such as `BuildingBasicData.BuildingArea`.
- Keeps only buildings listed in the cadastre allowlist.
- Keeps residential ones: use or kind name containing `māja`, `dzīvojam` or `dzīvokļ`, or a kind ID starting `1110`, `112` or `113`.
- Adds the address and building attributes.
- `material_classifier.py` labels each building `heavy`, `light`, `mixed` or `unknown` from its materials.

## Running it

This step has no command of its own: `run_pipeline.py` calls it in memory and passes the result to the next step. Nothing is written between steps 01 and 04; the only file is the finished dataset that step 05 reads.

Coordinates stay in the source system (LKS-92, EPSG:3059). Step 05 converts them to WGS84.

---

[← Step 00: Download inputs](00_download.md) · [Index](README.md) · [Step 02: Merge and deduplicate →](02_merge_and_dedup.md)
