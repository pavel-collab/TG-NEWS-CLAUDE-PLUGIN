#!/usr/bin/env python3
"""
Check whether a new fetch should be triggered (>N hours since last fetch).

Outputs JSON:
{
  "should_fetch": true,
  "start_date": "2026-04-29T10:00:00",
  "hours_since_last": 26.3,
  "last_fetched_at": "2026-04-29 10:00:00"
}

If no fetch has ever been done:
  {"should_fetch": true, "start_date": "...", "hours_since_last": null, "last_fetched_at": null}

start_date is always set: last fetch time OR (now - threshold_hours).

Usage:
    python tools/check_schedule.py
    python tools/check_schedule.py --threshold-hours 12
"""

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import db

DEFAULT_THRESHOLD_HOURS = 12


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--threshold-hours", type=float, default=DEFAULT_THRESHOLD_HOURS)
    args = parser.parse_args()

    db.init_db()

    last = db.get_last_fetch()
    now = datetime.now()

    if last is None:
        start_date = now - timedelta(hours=args.threshold_hours)
        print(json.dumps({
            "should_fetch": True,
            "start_date": start_date.isoformat(timespec="seconds"),
            "hours_since_last": None,
            "last_fetched_at": None,
        }))
        return

    last_dt = datetime.fromisoformat(last["fetched_at"])
    hours_since = (now - last_dt).total_seconds() / 3600

    print(json.dumps({
        "should_fetch": hours_since >= args.threshold_hours,
        "start_date": last_dt.isoformat(timespec="seconds"),
        "hours_since_last": round(hours_since, 1),
        "last_fetched_at": last["fetched_at"],
    }))


if __name__ == "__main__":
    main()
