"""American Community Survey 2019-2023 5-year estimates for New York tracts and school districts.

Source: Census Bureau table-based summary file (no API key needed),
  https://www2.census.gov/programs-surveys/acs/summary_file/2023/table-based-SF/data/5YRData/
Each table is one pipe-delimited file: GEO_ID|<TABLE>_E001|<TABLE>_M001|...
(E = estimate, M = margin of error). Negative sentinels (-666666666 etc.) mean
"no estimate" (too few households, suppressed) and become None.

Geographies kept (GEO_ID prefixes):
  1400000US36...  census tract, New York State
  9700000US36...  unified school district
  9500000US36...  elementary school district
"""

from __future__ import annotations

import requests

BASE = "https://www2.census.gov/programs-surveys/acs/summary_file/2023/table-based-SF/data/5YRData/acsdt5y2023-{t}.dat"
VINTAGE = "ACS 2019-2023 5-year"

# output field -> (table, column)
FIELDS = {
    "population": ("b01003", "B01003_E001"),
    "adults": ("b09021", "B09021_E001"),            # population 18 years and over
    "poverty_universe": ("b17001", "B17001_E001"),  # people whose poverty status is determined
    "below_poverty": ("b17001", "B17001_E002"),
    "median_income": ("b19013", "B19013_E001"),      # median household income, 2023 dollars
    "median_home_value": ("b25077", "B25077_E001"),  # owner-occupied units, owner's estimate
    "aggregate_income": ("b19025", "B19025_E001"),   # aggregate household income, 2023 dollars
}
KEEP_PREFIXES = ("1400000US36", "9700000US36", "9500000US36")


def parse_value(s: str):
    s = s.strip()
    if not s:
        return None
    try:
        v = float(s)
    except ValueError:
        return None
    return None if v < 0 else v


def parse_table(lines, columns: list[str], keep=KEEP_PREFIXES) -> dict[str, dict]:
    """{GEO_ID: {column: value}} for the geographies we keep. `lines` is any line iterable."""
    it = iter(lines)
    header = next(it).rstrip("\n").split("|")
    if header[0] != "GEO_ID" or any(c not in header for c in columns):
        raise ValueError(f"not an ACS table with {columns}: header starts {header[:4]}")
    idx = {c: header.index(c) for c in columns}
    out = {}
    for line in it:
        if not line.startswith(keep):
            continue
        parts = line.rstrip("\n").split("|")
        out[parts[0]] = {c: parse_value(parts[i]) for c, i in idx.items()}
    return out


def fetch_table(table: str, columns: list[str], session: requests.Session | None = None) -> dict[str, dict]:
    session = session or requests.Session()
    with session.get(BASE.format(t=table), stream=True, timeout=600) as r:
        r.raise_for_status()
        return parse_table((ln.decode("utf-8", "replace") for ln in r.iter_lines()), columns)


def geoid(geo_id: str) -> str:
    """'1400000US36061000100' -> '36061000100' (same key TIGER uses)."""
    return geo_id.split("US", 1)[1]


def fetch_all() -> dict[str, dict]:
    """{geoid: {field: value, ...}} for every kept geography."""
    by_table: dict[str, list[tuple[str, str]]] = {}
    for field, (table, col) in FIELDS.items():
        by_table.setdefault(table, []).append((field, col))
    rows: dict[str, dict] = {}
    with requests.Session() as s:
        for table, pairs in by_table.items():
            data = fetch_table(table, [c for _, c in pairs], s)
            for gid, vals in data.items():
                rec = rows.setdefault(geoid(gid), {"level": _level(gid)})
                for field, col in pairs:
                    rec[field] = vals[col]
    for rec in rows.values():
        u, b = rec.get("poverty_universe"), rec.get("below_poverty")
        rec["poverty_rate"] = (b / u) if (u and b is not None) else None
    return rows


def _level(gid: str) -> str:
    return {"140": "tract", "970": "unsd", "950": "elsd"}[gid[:3]]
