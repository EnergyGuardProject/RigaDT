#!/usr/bin/env python3
"""Runs the update on a schedule: 03:00 on the 20th of each month.

This is the container's command. If the last published GeoJSON is older than
CATCH_UP_DAYS when it starts (the VM or container was down on the 20th, or the
last update failed), an update runs a minute after start.

A failed update is tried again, up to ATTEMPTS times, an hour apart.
"""

import logging
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

ROOT = Path(__file__).resolve().parent
TIMEZONE = "Europe/Riga"
CATCH_UP_DAYS = 35
ATTEMPTS = 3
RETRY_SECONDS = 3600

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("scheduler")


def last_published():
    """When the newest GeoJSON in output/geojson_backup/ was published, from its name."""
    stamps = [datetime.strptime(p.stem.removeprefix("DT_data_enriched_"), "%Y-%m-%d_%H-%M-%S")
              for p in (ROOT / "output" / "geojson_backup").glob("DT_data_enriched_*.geojson")]
    return max(stamps, default=None)


def update() -> None:
    for attempt in range(1, ATTEMPTS + 1):
        log.info("Update, attempt %d of %d", attempt, ATTEMPTS)
        if subprocess.run([sys.executable, str(ROOT / "run_pipeline.py")], cwd=ROOT).returncode == 0:
            log.info("Update finished")
            return
        log.error("Update failed")
        if attempt < ATTEMPTS:
            time.sleep(RETRY_SECONDS)
    log.error("Update failed %d times; the next try is the next scheduled run or a restart", ATTEMPTS)


def main() -> None:
    scheduler = BlockingScheduler(timezone=TIMEZONE)
    scheduler.add_job(update, CronTrigger(day=20, hour=3, minute=0, timezone=TIMEZONE),
                      id="monthly-update", max_instances=1, coalesce=True,
                      misfire_grace_time=12 * 3600)

    last = last_published()
    if last is None or datetime.now() - last > timedelta(days=CATCH_UP_DAYS):
        log.info("Last published: %s; running an update in a minute", last or "never")
        scheduler.add_job(update, "date", run_date=datetime.now() + timedelta(minutes=1),
                          id="catch-up")
    else:
        log.info("Last published: %s", last)

    log.info("Next scheduled update: %s", scheduler.get_job("monthly-update").trigger.get_next_fire_time(
        None, datetime.now(scheduler.timezone)))
    scheduler.start()


if __name__ == "__main__":
    main()
