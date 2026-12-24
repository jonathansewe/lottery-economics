"""Read-only audit of the bundled draw index; no data is rebuilt.

Run from anywhere: python scripts/audit_archive.py [--official]
With --official, fetch a first/last/count summary from each NY Open Data
dataset. These counts are upstream records, not necessarily draw counts.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen


DRAW_ROOT = Path(__file__).resolve().parents[1] / "docs" / "data" / "draws"


def summarize(root: Path) -> dict:
    index = json.loads((root / "index.json").read_bytes())["games"]
    output = {}
    for game, entry in index.items():
        files = entry["files"]
        if not entry["available"]:
            if files:
                raise ValueError(f"{game}: unavailable but files are indexed")
            continue
        count, dates, periods = 0, set(), set()
        for spec in files:
            period = spec["period"]
            if not re.fullmatch(r"\d{4}(?:-(?:0[1-9]|1[0-2]))?", period):
                raise ValueError(f"{game}: invalid archive period {period!r}")
            relpath = f"{game}/{period}.json"
            path = (root / relpath).resolve()
            if spec["file"] != relpath or not path.is_relative_to(root.resolve()) or period in periods:
                raise ValueError(f"{game}: unsafe or repeated file for {period}")
            periods.add(period)
            raw = path.read_bytes()
            part = json.loads(raw)
            rows = part["rows"]
            if (len(raw) != spec["bytes"] or len(rows) != spec["rows"]
                    or part["game"] != game or part["period"] != period):
                raise ValueError(f"{relpath}: index does not match bundled file")
            for row in rows:
                drawn = date.fromisoformat(row[0])
                if not drawn.isoformat().startswith(period):
                    raise ValueError(f"{relpath}: {drawn} outside its period")
                dates.add(drawn)
            count += len(rows)
        if not dates:
            raise ValueError(f"{game}: no draw dates")
        ordered = sorted(dates)
        first, last = ordered[0].isoformat(), ordered[-1].isoformat()
        gap = max(((right - left).days for left, right in zip(ordered, ordered[1:])), default=0)
        if (first, last, count, gap) != (
                entry["first_draw"], entry["last_draw"], entry["rows"], entry["largest_gap_days"]):
            raise ValueError(f"{game}: bundled coverage does not match the index")
        output[game] = {
            "dataset_id": entry["dataset_id"], "first_draw": first, "last_draw": last,
            "bundled_rows": count, "bundled_files": len(files), "largest_date_interval_days": gap,
        }
    return output


def official_extent(dataset: str, where: str | None = None) -> dict:
    if not re.fullmatch(r"[a-z0-9]{4}-[a-z0-9]{4}", dataset):
        raise ValueError("Invalid NY Open Data dataset ID")
    query = {"$select": "min(draw_date) as earliest,max(draw_date) as latest,count(*) as source_rows"}
    if where:
        query["$where"] = where
    url = f"https://data.ny.gov/resource/{dataset}.json?{urlencode(query)}"
    try:
        with urlopen(url, timeout=12) as result:
            payload = json.load(result)
        if not isinstance(payload, list) or len(payload) != 1 or not isinstance(payload[0], dict):
            raise ValueError("Unexpected official summary shape")
        row = payload[0]
        count = row.get("source_rows")
        if not re.fullmatch(r"\d+", str(count)):
            raise ValueError("Invalid official row count")
        count = int(count)
        first, last = row.get("earliest"), row.get("latest")
        if count > 0:
            if not all(isinstance(d, str) and len(d) >= 10 for d in (first, last)):
                raise ValueError("Official summary has no valid date range")
            if date.fromisoformat(first[:10]) > date.fromisoformat(last[:10]):
                raise ValueError("Official summary date range is reversed")
        elif first is not None or last is not None:
            raise ValueError("Official summary has dates but zero rows")
        return {"status": "reported", "earliest": first, "latest": last, "source_rows": count}
    except (URLError, OSError, ValueError) as exc:
        return {"status": "unavailable", "error": str(exc)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--official", action="store_true", help="also check the official source extents")
    args = parser.parse_args()
    rows = summarize(DRAW_ROOT)
    if args.official:
        filters = {
            "ny_numbers": "midday_daily is not null or evening_daily is not null",
            "win4": "midday_win_4 is not null or evening_win_4 is not null",
        }
        for game, row in rows.items():
            row["official"] = official_extent(row["dataset_id"], filters.get(game))
    print(json.dumps(rows, indent=2))
    return int(args.official and any(row["official"]["status"] != "reported" for row in rows.values()))


if __name__ == "__main__":
    raise SystemExit(main())
