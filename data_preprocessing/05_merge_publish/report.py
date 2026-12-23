"""Step 5c: report what the update changed compared with what is published.

Compares the files of a prepared folder (built by steps 05a and 06) with the
current ones in ../data, before publish.py replaces them. The text ends with a
verdict line: "NEW DATA ADDED" or "NOTHING NEW".
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utils"))

from common import DATA, TARGET, load


def heat(props) -> dict:
    return props.get("heat_consumption_timeseries") or {}


def buildings(before: dict, after: dict) -> tuple[list[str], int]:
    old_features = {f["properties"]["CODE"]: f for f in before["features"]}
    new_features = {f["properties"]["CODE"]: f for f in after["features"]}
    old = {code: f["properties"] for code, f in old_features.items()}
    new = {code: f["properties"] for code, f in new_features.items()}
    added = new.keys() - old.keys()
    other = lambda props: {k: v for k, v in props.items() if k != "heat_consumption_timeseries"}
    changed = sum(
        1 for code in old.keys() & new.keys()
        if other(old[code]) != other(new[code])
        or old_features[code]["geometry"] != new_features[code]["geometry"]
    )
    new_months = revised = 0
    for code in old.keys() & new.keys():
        before_series, after_series = heat(old[code]), heat(new[code])
        new_months += len(after_series.keys() - before_series.keys())
        revised += sum(1 for m in before_series.keys() & after_series.keys()
                       if before_series[m] != after_series[m])
    for code in added:
        new_months += len(heat(new[code]))
    latest = lambda props: max((m for p in props.values() for m in heat(p)), default="-")
    with_heat = lambda props: sum(bool(heat(p)) for p in props.values())

    lines = [
        f"Buildings:    {len(old)} published -> {len(new)} "
        f"({len(added)} new, {changed} with changed attributes or shape)",
        f"Heat data:    {with_heat(old)} -> {with_heat(new)} buildings with a series; "
        f"latest month {latest(old)} -> {latest(new)}",
        f"              {new_months} new monthly values, {revised} earlier values revised by REA",
    ]
    return lines, len(added) + new_months


def air_quality(folder: Path) -> tuple[list[str], int]:
    existing = {p.name for p in DATA.glob("ikmnea-gaisa-dati-*-daily.json")}
    new = sorted(p.name for p in folder.glob("ikmnea-gaisa-dati-*-daily.json")
                 if p.name not in existing)
    months = [n.removeprefix("ikmnea-gaisa-dati-").removesuffix("-daily.json") for n in new]
    latest = max(existing | set(new)).removeprefix("ikmnea-gaisa-dati-").removesuffix("-daily.json")
    text = f"{len(new)} new month(s): {', '.join(months)}" if new else "no new month"
    return [f"Air quality:  {text} (latest {latest})"], len(new)


def weather(folder: Path) -> tuple[list[str], int]:
    def read(path):
        with path.open(encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))

    lines, total = [], 0
    for path in sorted(DATA.glob("meteo_data_*.csv")):
        old, new = read(path), read(folder / path.name)
        added = len(new) - len(old)
        total += added
        lines.append(f"Weather:      {path.stem.removeprefix('meteo_data_')} +{added} rows "
                     f"(latest {max(r['DATETIME'] for r in new)})")
    return lines, total


def report(folder: Path) -> str:
    lines, new = [], 0
    for part, count in (buildings(load(TARGET), load(folder / TARGET.name)),
                        air_quality(folder), weather(folder)):
        lines += part
        new += count
    lines.append("Result:       NEW DATA ADDED" if new else
                 "Result:       NOTHING NEW since the last update")
    return "\n".join(lines)
