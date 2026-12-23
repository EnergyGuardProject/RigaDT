"""Paths and helpers shared by the update steps."""

import json
from pathlib import Path
from typing import Any, Optional

import requests

ROOT = Path(__file__).resolve().parent.parent  # data_preprocessing/
DATA = ROOT.parent / "data"  # what the dashboard copy and the API serve
TARGET = DATA / "DT_data_enriched.json"

# Energy efficiency indicators (step 4); step 0 downloads this file.
ENERGY_FILE = "majas_energoefektivitates_raditaji.zip"
ENERGY_URL = (
    "https://data.gov.lv/dati/dataset/df5908be-3995-4a34-99a7-34e8d454b71b/"
    "resource/12b3dd61-42d3-4d28-9862-44e4481939bf/download/" + ENERGY_FILE
)


def download(url: str, path: Path) -> None:
    print(f"Downloading {url}", flush=True)
    with requests.get(url, stream=True, timeout=300) as response:
        response.raise_for_status()
        with path.open("wb") as handle:
            for chunk in response.iter_content(1 << 20):
                handle.write(chunk)


def load(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def normalize_cadastre(value: Any) -> Optional[str]:
    """Cadastre number as 14 digits (digits only, left-padded with zeros)."""
    digits = "".join(ch for ch in str(value or "") if ch.isdigit())
    return digits.zfill(14) if digits else None


def parse_float(value: Any) -> Optional[float]:
    """Number from text with a decimal comma or point; None if it is not one."""
    text = str(value if value is not None else "").strip().replace(" ", "")
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")  # 1.234,56
    else:
        text = text.replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def parse_int(value: Any) -> Optional[int]:
    number = parse_float(value)
    return None if number is None else int(round(number))
