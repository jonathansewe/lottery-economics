"""Download the money-side datasets from data.ny.gov into data/money/.

  Lottery Daily Retailer Sales (By Game): Beginning 2024   xyvi-fbb9
      aggregated server-side (SoQL GROUP BY) to a trailing 12 full months per retailer,
      because the raw table has ~14 million rows.
  Lottery Aid to Education: Beginning 2002                 9ypc-vjiq
  New York State School Aid: Beginning School Year 1996-97 9pb8-dg53 ("Total Formula-Based Aids")
  Current Liquor Authority Active Licenses                 9s3h-dpkz (off-premises retail classes)

Column meanings come from the dataset's own data dictionary: every game column is that day's
sales in dollars; DRAW_PAID / IG_PAID are prizes cashed at the store (money going OUT, not
sales); IG_SETTLES is scratch-off ("instant game") packs settled, the closest thing this
dataset has to scratch-off sales.

  python -m lottery.retail            # download everything into data/money/
"""

from __future__ import annotations

import argparse
import os
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "money"
SODA = "https://data.ny.gov/resource/{id}.json"

SALES_ID, AID_ID, STATE_AID_ID, LIQUOR_ID = "xyvi-fbb9", "9ypc-vjiq", "9pb8-dg53", "9s3h-dpkz"

# Sales columns grouped into the games a player recognises.
GAME_COLUMNS = {
    "numbers": ["numbers_day", "numbers_eve", "numbers_iw"],
    "win4": ["win4_day", "win4_eve", "win4_iw"],
    "take5": ["t5_day", "t5_eve", "take5_iw"],
    "pick10": ["pick10"],
    "lotto": ["lotto"],
    "mega_millions": ["mega", "megaplier", "jtj", "game0_mm_iw"],
    "powerball": ["powerball", "powerplay", "doubleplay"],
    "cash4life": ["c4l"],
    "millionaire_for_life": ["m4l"],
    "quick_draw": ["quick_draw", "qd_extra"],
    "other_draw": ["money_dots", "promo", "game1", "game2", "game3", "game4"],
}
SALES_COLUMNS = [c for cols in GAME_COLUMNS.values() for c in cols]
OUTFLOW_COLUMNS = ["draw_paid", "ig_settles", "ig_paid"]

# Liquor Authority license classes that sell alcohol to take away (off-premises).
LIQUOR_STORE_CLASSES = {"0100": "liquor store", "0091": "wine store"}
BEER_OFF_PREMISES_CLASSES = {"0081": "grocery (beer)", "0071": "grocery (beer)", "0082": "drug store (beer)"}


class RetailError(RuntimeError):
    pass


def soql(dataset: str, query: str, page: int = 50_000, retries: int = 4,
         session: requests.Session | None = None) -> list[dict]:
    """Run a SoQL query, paging with LIMIT/OFFSET appended to it."""
    session = session or requests.Session()
    headers = {"X-App-Token": os.environ["SOCRATA_APP_TOKEN"]} if os.environ.get("SOCRATA_APP_TOKEN") else {}
    rows, offset = [], 0
    while True:
        q = f"{query} LIMIT {page} OFFSET {offset}"
        for attempt in range(retries + 1):
            try:
                r = session.get(SODA.format(id=dataset), params={"$query": q}, headers=headers, timeout=900)
                r.raise_for_status()
                break
            except requests.RequestException as exc:
                if attempt == retries:
                    raise RetailError(f"{dataset}: {exc}") from exc
                time.sleep(2 ** (attempt + 1))
        got = r.json()
        rows.extend(got)
        if len(got) < page:
            return rows
        offset += page


def sales_window(today: date | None = None) -> tuple[date, date]:
    """The last 12 full calendar months: [start, end)."""
    today = today or date.today()
    end = date(today.year, today.month, 1)
    return date(end.year - 1, end.month, 1), end


def _num(df: pd.DataFrame, cols) -> pd.DataFrame:
    for c in cols:
        df[c] = pd.to_numeric(df.get(c, 0), errors="coerce").fillna(0.0)
    return df


def retailer_sales(start: date, end: date, session=None) -> pd.DataFrame:
    sums = ", ".join(f"sum({c}) as {c}" for c in SALES_COLUMNS + OUTFLOW_COLUMNS)
    q = (f"SELECT agtno, {sums}, count(*) as days "
         f"WHERE bus_day >= '{start.isoformat()}' AND bus_day < '{end.isoformat()}' GROUP BY agtno ORDER BY agtno")
    return tidy_sales(pd.DataFrame(soql(SALES_ID, q, session=session)))


def tidy_sales(df: pd.DataFrame) -> pd.DataFrame:
    """Per-retailer sums -> one column per game family + totals."""
    missing = [c for c in ["agtno"] + SALES_COLUMNS if c not in df.columns]
    if missing and len(df):
        # Socrata omits a sum column only if every value is null; anything else is a schema change.
        absent = [c for c in missing if c != "agtno"]
        if "agtno" in missing:
            raise RetailError(f"retailer sales: no agtno column; got {sorted(df.columns)}")
        for c in absent:
            df[c] = 0
    df = _num(df, SALES_COLUMNS + OUTFLOW_COLUMNS + ["days"])
    out = pd.DataFrame({"agtno": df["agtno"].astype(str)})
    for game, cols in GAME_COLUMNS.items():
        out[game] = df[cols].sum(axis=1)
    out["draw_sales"] = df[SALES_COLUMNS].sum(axis=1)
    out["instant_settled"] = df["ig_settles"]
    out["total_sales"] = out["draw_sales"] + out["instant_settled"]
    out["prizes_cashed"] = df["draw_paid"] + df["ig_paid"]
    out["days"] = df["days"].astype(int)
    if out["agtno"].duplicated().any():
        raise RetailError("retailer sales: duplicate agtno after GROUP BY")
    return out


def retailer_info(start: date, session=None) -> pd.DataFrame:
    q = (f"SELECT agtno, busnm, bustype, buscity, buszip, chain, georeference, max(bus_day) as last_day "
         f"WHERE bus_day >= '{start.isoformat()}' "
         f"GROUP BY agtno, busnm, bustype, buscity, buszip, chain, georeference ORDER BY agtno")
    return tidy_info(soql(SALES_ID, q, session=session))


def _coords(geo) -> tuple[float | None, float | None]:
    try:
        lon, lat = geo["coordinates"]
        return float(lon), float(lat)
    except (TypeError, KeyError, ValueError):
        return None, None


def tidy_info(records: list[dict]) -> pd.DataFrame:
    """One row per retailer: its most recent name/type/location."""
    rows = []
    for r in records:
        lon, lat = _coords(r.get("georeference"))
        rows.append({"agtno": str(r["agtno"]), "name": r.get("busnm", ""), "type": r.get("bustype", ""),
                     "city": r.get("buscity", ""), "zip": str(r.get("buszip", ""))[:5],
                     "chain": str(r.get("chain", "0")), "lon": lon, "lat": lat,
                     "last_day": str(r.get("last_day", ""))[:10]})
    df = pd.DataFrame(rows, columns=["agtno", "name", "type", "city", "zip", "chain", "lon", "lat", "last_day"])
    # Several rows per agent if its details changed: keep the latest, preferring one with coordinates.
    df["_has_geo"] = df["lon"].notna()
    df = df.sort_values(["agtno", "last_day", "_has_geo"]).drop_duplicates("agtno", keep="last")
    return df.drop(columns="_has_geo").reset_index(drop=True)


def lottery_aid(session=None) -> pd.DataFrame:
    rows = soql(AID_ID, "SELECT beginning_fiscal_year, ending_fiscal_year, county, school_district, amount_of_aid "
                        "ORDER BY beginning_fiscal_year, school_district", session=session)
    df = pd.DataFrame(rows)
    df["year"] = pd.to_numeric(df["beginning_fiscal_year"]).astype(int)
    df["lottery_aid"] = pd.to_numeric(df["amount_of_aid"], errors="coerce").fillna(0.0)
    return df[["year", "county", "school_district", "lottery_aid"]]


def state_aid(session=None) -> pd.DataFrame:
    """Total formula-based state aid per district per enacted budget (school year)."""
    rows = soql(STATE_AID_ID, "SELECT event, beds_code, county, district, school_year "
                              "WHERE aid_category = 'Total Formula-Based Aids' ORDER BY event, beds_code",
                session=session)
    df = pd.DataFrame(rows)
    df["year"] = df["event"].str.slice(0, 4).astype(int)   # "2024-25 Enacted Budget" -> 2024
    df["formula_aid"] = pd.to_numeric(df["school_year"], errors="coerce").fillna(0.0)
    df["beds_code"] = df["beds_code"].astype(str).str.zfill(6)
    return df[["year", "beds_code", "county", "district", "formula_aid"]]


def liquor_licenses(session=None) -> pd.DataFrame:
    classes = {**LIQUOR_STORE_CLASSES, **BEER_OFF_PREMISES_CLASSES}
    in_list = ", ".join(f"'{c}'" for c in classes)
    rows = soql(LIQUOR_ID, "SELECT licensepermitid, class, description, legalname, actualaddressofpremises, city, "
                           f"zipcode, premisescounty, georeference WHERE class in ({in_list}) ORDER BY licensepermitid",
                session=session)
    out = []
    for r in rows:
        lon, lat = _coords(r.get("georeference"))
        cls = r.get("class", "")
        out.append({"license": r.get("licensepermitid"), "class": cls, "kind": classes.get(cls, ""),
                    "liquor_store": cls in LIQUOR_STORE_CLASSES, "name": r.get("legalname", ""),
                    "address": r.get("actualaddressofpremises", ""), "zip": str(r.get("zipcode", ""))[:5],
                    "county": r.get("premisescounty", ""), "lon": lon, "lat": lat})
    return pd.DataFrame(out)


def statewide_daily_sales(session=None) -> pd.DataFrame:
    """New York's whole-state sales per game per day (sum over every retailer), one row per day.

    Server-side GROUP BY, so this is ~365 rows a year however many retailers report."""
    sums = ", ".join(f"sum({c}) as {c}" for c in SALES_COLUMNS)
    rows = soql(SALES_ID, f"SELECT bus_day, {sums}, count(*) as reports GROUP BY bus_day ORDER BY bus_day",
                session=session)
    df = pd.DataFrame(rows)
    if df.empty:
        raise RetailError("statewide sales query returned no rows")
    df["bus_day"] = df["bus_day"].str.slice(0, 10)
    for c in SALES_COLUMNS + ["reports"]:
        # Socrata leaves a field out when its value is null (e.g. m4l before the game existed).
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0) if c in df else 0.0
    df[SALES_COLUMNS] = df[SALES_COLUMNS].round(2)
    df["reports"] = df["reports"].astype(int)
    return df[["bus_day", "reports"] + SALES_COLUMNS]


def ingest(today: date | None = None) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    start, end = sales_window(today)
    with requests.Session() as s:
        print("retail: fetching retailer_sales", flush=True)
        sales = retailer_sales(start, end, s)
        print("retail: fetching retailer_info", flush=True)
        info = retailer_info(start, s)
        print("retail: fetching lottery_aid", flush=True)
        aid = lottery_aid(s)
        print("retail: fetching state_aid", flush=True)
        sa = state_aid(s)
        print("retail: fetching liquor_licenses", flush=True)
        liq = liquor_licenses(s)
        print("retail: fetching statewide_daily_sales", flush=True)
        daily = statewide_daily_sales(s)
    daily.to_csv(OUT / "ny_sales_daily.csv", index=False)
    retailers = info.merge(sales, on="agtno", how="inner")
    money_cols = list(GAME_COLUMNS) + ["draw_sales", "instant_settled", "total_sales", "prizes_cashed"]
    retailers[money_cols] = retailers[money_cols].round(2)
    retailers[["lon", "lat"]] = retailers[["lon", "lat"]].round(6)   # ~0.1 m; never round to cents
    retailers.to_csv(OUT / "retailers.csv", index=False)
    aid["lottery_aid"] = aid["lottery_aid"].round(2)
    aid.to_csv(OUT / "lottery_aid.csv", index=False)
    sa["formula_aid"] = sa["formula_aid"].round(0)
    sa.to_csv(OUT / "state_aid.csv", index=False)
    liq.to_csv(OUT / "liquor.csv", index=False)
    meta = {"sales_window": [start.isoformat(), end.isoformat()], "retailers": len(retailers),
            "retailers_without_location": int(retailers["lon"].isna().sum()),
            "lottery_aid_years": [int(aid["year"].min()), int(aid["year"].max())],
            "state_aid_years": [int(sa["year"].min()), int(sa["year"].max())],
            "liquor_licenses": len(liq), "statewide_sales_days": [daily["bus_day"].min(), daily["bus_day"].max()],
            "downloaded": date.today().isoformat()}
    pd.Series(meta).to_json(OUT / "meta.json", indent=1)
    return meta


def main(argv=None) -> int:
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args(argv)
    print(ingest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
