"""Step 5b: make prepared files live, keeping what they replace.

Every file in the folder replaces the file of the same name in ../data, and each
published GeoJSON is also kept in output/geojson_backup/.
"""

import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utils"))

from common import DATA, ROOT, TARGET

GEOJSON_BACKUPS = ROOT / "output" / "geojson_backup"  # one copy of every published version


def publish(source: Path) -> str:
    """Publish the folder's files; returns the name of the GeoJSON backup."""
    files = sorted(source.iterdir())
    if not files:
        raise RuntimeError(f"Nothing to publish in {source}")
    backup = ""
    for new in files:
        path = DATA / new.name
        temporary = path.with_name(path.name + ".tmp")
        shutil.copyfile(new, temporary)
        os.replace(temporary, path)  # readers never see a half-written file
        print(f"Published {path}")
        if path == TARGET:
            GEOJSON_BACKUPS.mkdir(exist_ok=True)
            stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            backup = f"{path.stem}_{stamp}.geojson"
            shutil.copy2(path, GEOJSON_BACKUPS / backup)
    return backup

