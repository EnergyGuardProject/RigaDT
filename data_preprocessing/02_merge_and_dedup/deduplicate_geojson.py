"""Step 2a: keep one feature per cadastre number (the first one)."""

from collections import defaultdict
from typing import Any, Dict


def deduplicate(data: Dict[str, Any]) -> Dict[str, Any]:
    """The collection without repeated CODEs. Features without a CODE are kept."""
    by_code = defaultdict(list)
    without_code = []
    for feature in data["features"]:
        code = feature.get("properties", {}).get("CODE")
        if code:
            by_code[code].append(feature)
        else:
            without_code.append(feature)

    features = [group[0] for group in by_code.values()] + without_code
    print(f"Deduplicated: {len(data['features'])} -> {len(features)} features")
    return {**data, "features": features}
