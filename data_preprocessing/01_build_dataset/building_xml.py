"""Read the State Land building XML exports into flat records."""

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def flatten(item: ET.Element) -> Dict[str, str]:
    """One building's nested XML as {"Parent.Child.Leaf": "value|value"}; empty leaves are left out."""
    values: Dict[str, List[str]] = {}

    def visit(element: ET.Element, path: List[str]) -> None:
        path = path + [local_name(element.tag)]
        children = list(element)
        if not children:
            value = " ".join((element.text or "").split())
            if value:
                values.setdefault(".".join(path[1:]), []).append(value)
            return
        for child in children:
            visit(child, path)

    visit(item, [])
    return {key: "|".join(dict.fromkeys(items)) for key, items in values.items()}


def read_buildings(folder: Path) -> List[Dict[str, str]]:
    """All BuildingItemData records of the XML files in a folder."""
    xml_files = sorted(folder.glob("*.xml"))
    if not xml_files:
        raise FileNotFoundError(f"No XML files found in {folder}")
    records = [
        flatten(element)
        for xml_file in xml_files
        for element in ET.parse(xml_file).getroot().iter()
        if local_name(element.tag) == "BuildingItemData"
    ]
    if not records:
        raise ValueError(f"No BuildingItemData records found in {folder}")
    return records
