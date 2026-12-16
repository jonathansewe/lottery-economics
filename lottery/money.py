"""Where lottery money comes from and where it goes (v3).

Reads data/money/*.csv (from lottery.retail), Census geography (lottery.geo) and ACS
(lottery.acs); writes docs/data/money/*.json and *.geojson for the site.

Everything here is either an accounting identity or a correlation. Nothing in it is a
causal estimate, and the site says so.

  python -m lottery.money          # needs data/money/ (run python -m lottery.retail first)
"""

from __future__ import annotations

import difflib
import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sps

from . import acs, geo

ROOT = Path(__file__).resolve().parent.parent
IN = ROOT / "data" / "money"
CACHE = ROOT / "data" / "geo"
OUT = ROOT / "docs" / "data" / "money"

# ---------------------------------------------------------------------------
# Published facts (read from the PDF itself, not from search snippets)
# ---------------------------------------------------------------------------
ANNUAL_REPORT = {
    "source": "NYS Gaming Commission 2024 Annual Report, Division of Lottery, p. 28 'Where do lottery dollars go?'",
    "url": "https://gaming.ny.gov/system/files/documents/2025/09/annualreport_2024_final.pdf",
    "fiscal_year": "2024-25",
    "traditional_sales": 7.81e9,
    # Shares of traditional (non-video) sales, as printed. They sum to 100%.
    "split": [
        {"key": "prizes", "label": "Prizes", "share": 0.597},
        {"key": "education", "label": "Aid to education", "share": 0.314},
        {"key": "retailers", "label": "Retailer commissions", "share": 0.059},
        {"key": "contractors", "label": "Gaming contractor fees and other direct expenses", "share": 0.014},
        {"key": "operations", "label": "Other operating expenses", "share": 0.016},
    ],
    "vlt_education": 1.1e9,       # video lottery terminals' contribution, same page
    "total_education": 3.6e9,
}
# Education aid / sales by game family, p. 27 of the same report. Game names there are
# images; each figure was matched to a game by its sales total against data/money/retailers.csv
# (e.g. $565.7M at 30.5% = Quick Draw, $566M in the retailer data). Daily games 50.5%,
# jackpot games 40.5%, Quick Draw 30.5%, scratch-offs 21.6%.
EDUCATION_SHARE = {
    "numbers": 0.505, "win4": 0.505, "take5": 0.505, "pick10": 0.505, "lotto": 0.505,
    "mega_millions": 0.405, "powerball": 0.405, "cash4life": 0.405, "millionaire_for_life": 0.405,
    "quick_draw": 0.305, "other_draw": 0.405, "instant_settled": 0.216,
}
EDUCATION_SHARE_NOTE = ("Per-game education shares: annual report p. 27 (education aid / sales by game). "
                        "Lotto and Pick 10 are grouped with the daily games at 50.5% as printed.")
COMPTROLLER_1998 = {
    "claim": "A 1998 State Comptroller report concluded the lottery had not increased school aid in New York.",
    "url": "https://govinfo.library.unt.edu/ngisc/meetings/mar1698/mccall.pdf",
    "verified": "search snippet only",
}
FORMULA_SENTENCE = {
    "quote": ("Lottery revenue is distributed to local school districts by the same statutory formula used to "
              "distribute other state aid to education."),
    "source": ANNUAL_REPORT["url"],
}

# Agents whose sales are not walk-in sales at that address: online couriers (sell for players
# anywhere in the state), the Lottery's own subscription outlet, corporate head offices.
# Kept in statewide totals, left out of every neighbourhood and district figure.
NON_LOCAL_TYPES = {"COURIER", "LOTTERY-VENDOR", "CORPORATE HQ"}

MIN_ADULTS = 200          # tracts with fewer adults are left out of per-adult figures (parks, airports, CBD)
QUINTILES = 5

# ---------------------------------------------------------------------------
# Name crosswalks (school districts are named three different ways)
# ---------------------------------------------------------------------------
_SUFFIX = re.compile(r"\b(CENTRAL|CITY|UNION FREE|COMMON|PUBLIC|CONSOLIDATED)?\s*(SCHOOL DISTRICT|SCHOOL|SCH DIST)\b.*$"
                     r"|\b(CSD|UFSD|CENT|SD)\b.*$")


_ABBREV = [(r"^S\.?\s+", "SOUTH "), (r"^N\.?\s+", "NORTH "), (r"^E\.?\s+", "EAST "), (r"^W\.?\s+", "WEST "),
           (r"^V\s+STR\b", "VALLEY STREAM"), (r"\bVLY\b", "VALLEY")]


def name_key(name: str) -> str:
    """'Allegany - Limestone Central School District' -> 'ALLEGANYLIMESTONE'."""
    n = re.sub(r"\(.*?\)", " ", str(name).upper())
    n = _SUFFIX.sub("", n)
    for short, full in _ABBREV:
        n = re.sub(short, full, n)
    n = n.replace("SAINT", "ST").replace("MOUNT", "MT")
    return re.sub(r"[^A-Z]", "", n)


def match_names(names, candidates, fuzzy: bool) -> dict[str, tuple[str, str]]:
    """{name: (candidate, method)} using exact key, then unique prefix (truncated names), then
    (optionally) a fuzzy match that must be clearly better than the runner-up. Unmatched names are left out."""
    by_key: dict[str, list[str]] = {}
    for c in candidates:
        by_key.setdefault(name_key(c), []).append(c)
    out = {}
    for n in names:
        k = name_key(n)
        if len(by_key.get(k, [])) == 1:
            out[n] = (by_key[k][0], "exact")
            continue
        pre = [c for kk, cs in by_key.items() for c in cs if len(k) >= 6 and kk.startswith(k)]
        if len(pre) == 1:
            out[n] = (pre[0], "prefix")
            continue
        if fuzzy and k:
            best = difflib.get_close_matches(k, list(by_key), n=2, cutoff=0.75)
            if best and len(by_key[best[0]]) == 1:
                r1 = difflib.SequenceMatcher(None, k, best[0]).ratio()
                r2 = difflib.SequenceMatcher(None, k, best[1]).ratio() if len(best) > 1 else 0
                if r1 - r2 > 0.05:
                    out[n] = (by_key[best[0]][0], "fuzzy")
    return out


# Hand-checked: lottery-aid name (county, name as printed) -> state-aid BEDS code.
AID_OVERRIDES = {
    ("Otsego", "CHERRY VLY-SPR"): "472202", ("Schoharie", "COBLESKL-RICHM"): "541102",
    ("Suffolk", "COMSEWOGUE"): "580203", ("Columbia", "COPAKE-TACONIC"): "100501",
    ("Monroe", "E. IRONDEQUOIT"): "260801", ("Onondaga", "E SYRACUSE-MIN"): "420401",
    ("Chenango", "GRGETWN-SO OTS"): "081401", ("Erie", "MARYVALE"): "140702", ("Erie", "SLOAN"): "140709",
    ("Schenectady", "MOHONASEN"): "530515", ("Orange", "VALLEY-MONTGMR"): "441301",
    ("Nassau", "VALLEY STR CHS"): "280251", ("Nassau", "V STR THIRTEEN"): "280213",
    ("Nassau", "V STR TWENTY-F"): "280224", ("Herkimer", "VAN HORNSVILLE"): "211701",
    ("Orange", "VALLEY-MONTGOMERY"): "441301", ("Nassau", "VALLEY STREAM CHS"): "280251",
}
# Hand-checked: state-aid BEDS code -> Census TIGER school district GEOID.
BEDS_TO_GEOID_OVERRIDES = {
    "120501": "3608910", "212001": "3630930", "280213": "3629430", "280224": "3629460", "280230": "3629490",
    "580913": "3629070", "060201": "3627660", "630300": "3612240", "630918": "3602310", "660302": "3629040",
    "660401": "3628650", "070902": "3610590", "500401": "3628320", "520601": "3610230",
}


def crosswalk(aid: pd.DataFrame, state: pd.DataFrame, tiger_names: dict[str, str]) -> pd.DataFrame:
    """One row per (lottery-aid county+name) with its BEDS code and TIGER GEOID where found."""
    latest = state[state["year"] == state["year"].max()]
    beds_name = latest.set_index("beds_code")["district"].to_dict()
    rows = []
    overrides = {(c.upper(), n.upper()): b for (c, n), b in AID_OVERRIDES.items()}
    # Statewide fallback: an exact name key that exists in only one district anywhere
    # (the 2025 file lists New York City under county "New York").
    keys_all: dict[str, list[str]] = {}
    for b, n in beds_name.items():
        keys_all.setdefault(name_key(n), []).append(b)
    names = aid[["county", "school_district"]].drop_duplicates()
    for county, grp in names.groupby("county"):
        cands = latest[latest["county"].str.upper() == str(county).upper()]
        by_name = cands.set_index("district")["beds_code"].to_dict()
        m = match_names(grp["school_district"].tolist(), list(by_name), fuzzy=True)
        for n in grp["school_district"]:
            ov = overrides.get((str(county).upper(), str(n).upper()))
            glob = keys_all.get(name_key(n), [])
            if ov:
                rows.append((county, n, ov, "override"))
            elif n in m:
                rows.append((county, n, by_name[m[n][0]], m[n][1]))
            elif len(glob) == 1:
                rows.append((county, n, glob[0], "exact-statewide"))
            else:
                rows.append((county, n, None, "unmatched"))
    cw = pd.DataFrame(rows, columns=["county", "school_district", "beds_code", "aid_match"])
    # BEDS -> TIGER: no county in TIGER, so no fuzzy matching here (it paired Ramapo with East Ramapo).
    tm = match_names(list(beds_name.values()), list(tiger_names.values()), fuzzy=False)
    name_to_geoid = {v: k for k, v in tiger_names.items()}
    def geoid_for(b):
        if b is None or b != b:
            return None, "unmatched"
        if b in BEDS_TO_GEOID_OVERRIDES:
            return BEDS_TO_GEOID_OVERRIDES[b], "override"
        hit = tm.get(beds_name.get(b))
        return (name_to_geoid[hit[0]], hit[1]) if hit else (None, "unmatched")
    g = [geoid_for(b) for b in cw["beds_code"]]
    cw["geoid"] = [x[0] for x in g]
    cw["geo_match"] = [x[1] for x in g]
    cw["district_name"] = [beds_name.get(b) for b in cw["beds_code"]]
    return cw


# ---------------------------------------------------------------------------
# Statistics helpers
# ---------------------------------------------------------------------------
def weighted_quintiles(df: pd.DataFrame, by: str, weight: str, n: int = QUINTILES) -> pd.Series:
    """Quintile labels 1..n so each holds ~1/n of total weight (people), sorted by `by`."""
    d = df.sort_values(by)
    cum = d[weight].cumsum() / d[weight].sum()
    q = np.minimum((cum * n - 1e-9).astype(int) + 1, n)
    return q.reindex(df.index)


def spearman(x, y) -> dict:
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    r, p = sps.spearmanr(x[ok], y[ok])
    return {"rho": float(r), "p": float(p), "n": int(ok.sum())}


def ols(x, y) -> dict:
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3:
        return None
    res = sps.linregress(x, y)
    t = sps.t.ppf(0.975, len(x) - 2)
    return {"slope": float(res.slope), "intercept": float(res.intercept), "r": float(res.rvalue),
            "p": float(res.pvalue), "slope_ci95": [float(res.slope - t * res.stderr), float(res.slope + t * res.stderr)],
            "n": int(len(x))}


def education_generated(df: pd.DataFrame) -> pd.Series:
    """Dollars for education implied by each row's game mix (annual-report shares)."""
    return sum(df[c] * s for c, s in EDUCATION_SHARE.items() if c in df.columns)


# ---------------------------------------------------------------------------
# Analyses
# ---------------------------------------------------------------------------
def audit_series(aid: pd.DataFrame, state: pd.DataFrame) -> dict:
    """Lottery aid vs total formula aid, statewide, by school year."""
    la = aid.groupby("year")["lottery_aid"].sum()
    fa = state.groupby("year")["formula_aid"].sum()
    years = sorted(set(la.index) & set(fa.index))
    rows = [{"year": int(y), "lottery_aid": float(la[y]), "formula_aid": float(fa[y]),
             "other_aid": float(fa[y] - la[y]), "share": float(la[y] / fa[y])} for y in years]
    # Consecutive years only (the state-aid table skips 2001-02 and 2010-11).
    deltas = [{"year": b["year"], "d_lottery": b["lottery_aid"] - a["lottery_aid"],
               "d_other": b["other_aid"] - a["other_aid"], "d_total": b["formula_aid"] - a["formula_aid"]}
              for a, b in zip(rows, rows[1:]) if b["year"] == a["year"] + 1]
    fit = ols([d["d_lottery"] for d in deltas], [d["d_other"] for d in deltas])
    falls = [d for d in deltas if d["d_lottery"] < 0]
    return {"series": rows, "deltas": deltas, "offset_fit": fit, "lottery_fell": falls,
            "first": rows[0], "last": rows[-1]}


def aid_share_by_district(aid: pd.DataFrame, state: pd.DataFrame, cw: pd.DataFrame, year: int) -> dict:
    a = aid[aid["year"] == year].merge(cw, on=["county", "school_district"], how="left")
    a = a.dropna(subset=["beds_code"]).groupby("beds_code", as_index=False)["lottery_aid"].sum()
    s = state[state["year"] == year][["beds_code", "district", "formula_aid"]]
    m = a.merge(s, on="beds_code", how="inner")
    m = m[m["formula_aid"] > 0]
    m["share"] = m["lottery_aid"] / m["formula_aid"]
    statewide = aid[aid["year"] == year]["lottery_aid"].sum() / state[state["year"] == year]["formula_aid"].sum()
    q = m["share"].quantile([0.1, 0.25, 0.5, 0.75, 0.9]).to_dict()
    within = float(((m["share"] - statewide).abs() <= 0.01).mean())
    return {"year": year, "statewide_share": float(statewide), "n": int(len(m)),
            "quantiles": {str(k): float(v) for k, v in q.items()}, "within_1pt_of_statewide": within,
            "matched_aid_share": float(m["lottery_aid"].sum() / aid[aid["year"] == year]["lottery_aid"].sum()),
            "hist": np.histogram(m["share"].clip(0, 0.3), bins=30, range=(0, 0.3))[0].tolist()}


def tract_table(retailers: pd.DataFrame, liquor: pd.DataFrame, acs_rows: dict) -> pd.DataFrame:
    rows = [dict(geoid=g, **{k: v for k, v in r.items() if k != "level"}) for g, r in acs_rows.items()
            if r["level"] == "tract"]
    t = pd.DataFrame(rows).set_index("geoid")
    money_cols = list(EDUCATION_SHARE) + ["draw_sales", "total_sales", "prizes_cashed"]
    s = retailers.dropna(subset=["tract"]).groupby("tract")[money_cols].sum()
    s["education"] = education_generated(s)
    s["n_retailers"] = retailers.dropna(subset=["tract"]).groupby("tract").size()
    lq = liquor.dropna(subset=["tract"])
    s2 = pd.DataFrame({"n_liquor_stores": lq[lq["liquor_store"]].groupby("tract").size(),
                       "n_beer_licenses": lq[~lq["liquor_store"]].groupby("tract").size()})
    t = t.join(s, how="left").join(s2, how="left")
    fill = money_cols + ["education", "n_retailers", "n_liquor_stores", "n_beer_licenses"]
    t[fill] = t[fill].fillna(0)
    return t


def by_quintile(t: pd.DataFrame, label: str) -> dict:
    d = t[(t["adults"] >= MIN_ADULTS) & t["poverty_rate"].notna()].copy()
    d["q"] = weighted_quintiles(d, "poverty_rate", "adults")
    g = d.groupby("q").agg(adults=("adults", "sum"), sales=("total_sales", "sum"), draw=("draw_sales", "sum"),
                           instant=("instant_settled", "sum"), education=("education", "sum"),
                           retailers=("n_retailers", "sum"), liquor=("n_liquor_stores", "sum"),
                           pov_lo=("poverty_rate", "min"), pov_hi=("poverty_rate", "max"),
                           below=("below_poverty", "sum"), universe=("poverty_universe", "sum"),
                           income=("aggregate_income", "sum"), tracts=("adults", "size"))
    out = []
    for q, r in g.iterrows():
        out.append({"quintile": int(q), "poverty_range": [float(r.pov_lo), float(r.pov_hi)],
                    "poverty_rate": float(r.below / r.universe), "adults": float(r.adults), "tracts": int(r.tracts),
                    "sales_per_adult": float(r.sales / r.adults), "draw_per_adult": float(r.draw / r.adults),
                    "instant_per_adult": float(r.instant / r.adults),
                    "share_of_income": float(r.sales / r.income) if r.income else None,
                    "education_per_dollar": float(r.education / r.sales) if r.sales else None,
                    "retailers_per_10k": float(r.retailers / r.adults * 1e4),
                    "liquor_per_10k": float(r.liquor / r.adults * 1e4)})
    rho = spearman(d["poverty_rate"], d["total_sales"] / d["adults"])
    return {"label": label, "quintiles": out, "tract_spearman": rho, "tracts_used": int(len(d)),
            "ratio_top_to_bottom": out[-1]["sales_per_adult"] / out[0]["sales_per_adult"]}


def district_flow(retailers: pd.DataFrame, aid: pd.DataFrame, cw: pd.DataFrame, acs_rows: dict,
                  tiger_names: dict, year: int) -> dict:
    s = retailers.dropna(subset=["district"]).groupby("district")[list(EDUCATION_SHARE) + ["total_sales"]].sum()
    s["education"] = education_generated(s)
    a = aid[aid["year"] == year].merge(cw, on=["county", "school_district"], how="left")
    a = a.dropna(subset=["geoid"]).groupby("geoid")["lottery_aid"].sum()
    rows = []
    for gid, name in tiger_names.items():
        r = acs_rows.get(gid, {})
        sales = float(s["total_sales"].get(gid, 0.0))
        edu = float(s["education"].get(gid, 0.0))
        rows.append({"geoid": gid, "name": name, "adults": r.get("adults"), "poverty_rate": r.get("poverty_rate"),
                     "median_income": r.get("median_income"), "sales": sales, "education_generated": edu,
                     "lottery_aid": float(a.get(gid, np.nan)) if gid in a.index else None})
    d = pd.DataFrame(rows)
    ok = d.dropna(subset=["lottery_aid", "adults", "poverty_rate"])
    ok = ok[(ok["adults"] >= 1000) & (ok["sales"] > 0)].copy()
    ok["aid_per_edu_dollar"] = ok["lottery_aid"] / ok["education_generated"]
    ok["sales_per_adult"] = ok["sales"] / ok["adults"]
    ok["aid_per_adult"] = ok["lottery_aid"] / ok["adults"]
    # New York City is one district with ~43% of the state's adults: it would fill most of three
    # population-weighted fifths by itself. Fifths are computed for the rest of the state; NYC is reported alone.
    rest = ok[ok["geoid"] != geo.NYC_DISTRICT_GEOID].copy()
    rest["q"] = weighted_quintiles(rest, "poverty_rate", "adults")
    quint = []
    for q, g in rest.groupby("q"):
        quint.append({"quintile": int(q), "districts": int(len(g)), "adults": float(g.adults.sum()),
                      "poverty_rate": float((g.poverty_rate * g.adults).sum() / g.adults.sum()),
                      "sales_per_adult": float(g.sales.sum() / g.adults.sum()),
                      "aid_per_adult": float(g.lottery_aid.sum() / g.adults.sum()),
                      "aid_per_edu_dollar": float(g.lottery_aid.sum() / g.education_generated.sum())})
    nyc = ok[ok["geoid"] == geo.NYC_DISTRICT_GEOID]
    tot = {"sales": float(d["sales"].sum()), "education_generated": float(d["education_generated"].sum()),
           "lottery_aid": float(d["lottery_aid"].dropna().sum())}
    nyc_row = None
    if len(nyc):
        n = nyc.iloc[0]
        nyc_row = {"sales": float(n.sales), "education_generated": float(n.education_generated),
                   "lottery_aid": float(n.lottery_aid), "adults": float(n.adults),
                   "share_of_sales": float(n.sales / tot["sales"]), "share_of_aid": float(n.lottery_aid / tot["lottery_aid"]),
                   "share_of_adults": float(n.adults / d["adults"].dropna().sum())}
    keep = ["geoid", "name", "adults", "poverty_rate", "median_income", "sales", "education_generated",
            "lottery_aid", "aid_per_edu_dollar", "sales_per_adult", "aid_per_adult"]
    return {"year": year, "districts": ok[keep].round(4).to_dict("records"), "quintiles": quint,
            "spearman_sales_per_adult": spearman(rest["poverty_rate"], rest["sales_per_adult"]),
            "spearman_aid_per_edu_dollar": spearman(rest["poverty_rate"], rest["aid_per_edu_dollar"]),
            "quintiles_exclude": "New York City",
            "totals": tot, "nyc": nyc_row, "n": int(len(ok)),
            "unmatched_aid": float(aid[aid["year"] == year]["lottery_aid"].sum() - a.sum())}


def overlap(retailers: pd.DataFrame, liquor: pd.DataFrame, radius_m: float = 25.0) -> dict:
    """How many lottery retailers stand within `radius_m` of an off-premises alcohol license."""
    r = retailers.dropna(subset=["lon", "lat"])
    lq = liquor.dropna(subset=["lon", "lat"])
    lat0 = math.radians(42.0)
    def xy(df):
        return np.c_[np.radians(df["lon"].to_numpy()) * math.cos(lat0) * 6_371_000,
                     np.radians(df["lat"].to_numpy()) * 6_371_000]
    from scipy.spatial import cKDTree
    out = {"radius_m": radius_m, "retailers": int(len(r))}
    for label, sub in (("any_alcohol", lq), ("liquor_store", lq[lq["liquor_store"]])):
        tree = cKDTree(xy(sub))
        d, _ = tree.query(xy(r), k=1)
        out[label] = float((d <= radius_m).mean())
    out["type_liquor"] = int((retailers["type"].str.upper() == "LIQUOR").sum())
    return out


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
ACS_CSV = CACHE / "acs_ny.csv"   # committed: ACS 5-year changes once a year, the raw tables are ~250 MB


def load_acs(refresh: bool = False) -> dict:
    """{geoid: {...}} from the committed CSV; downloads and writes it if missing."""
    if refresh or not ACS_CSV.exists():
        rows = acs.fetch_all()
        CACHE.mkdir(parents=True, exist_ok=True)
        df = pd.DataFrame.from_dict(rows, orient="index")
        df.index.name = "geoid"
        df["poverty_rate"] = df["poverty_rate"].round(5)
        df.to_csv(ACS_CSV)
    df = pd.read_csv(ACS_CSV, dtype={"geoid": str}).set_index("geoid")
    return {g: {k: (None if pd.isna(v) else v) for k, v in r.items()} for g, r in df.to_dict("index").items()}


def load_inputs():
    retailers = pd.read_csv(IN / "retailers.csv", dtype={"agtno": str, "zip": str, "chain": str})
    aid = pd.read_csv(IN / "lottery_aid.csv")
    state = pd.read_csv(IN / "state_aid.csv", dtype={"beds_code": str})
    liquor = pd.read_csv(IN / "liquor.csv", dtype={"class": str, "zip": str})
    meta = json.loads((IN / "meta.json").read_text())
    return retailers, aid, state, liquor, meta


def _json(obj, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, separators=(",", ":"), allow_nan=False, default=_default))


def _default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if not np.isfinite(o) else float(o)
    raise TypeError(type(o))


def _clean(obj):
    """NaN/inf -> None, recursively (JSON has no NaN)."""
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean(v) for v in obj]
    if isinstance(obj, float) and not math.isfinite(obj):
        return None
    return obj


def build() -> dict:
    retailers, aid, state, liquor, meta = load_inputs()
    tracts = geo.tiger("tract")
    districts = geo.tiger("unsd") + geo.tiger("elsd")
    tiger_names = {a["GEOID"]: a["NAME"] for a, _ in districts}
    acs_rows = load_acs()

    tix = geo.PointIndex([(a["GEOID"], g) for a, g in tracts])
    dix = geo.PointIndex([(a["GEOID"], g) for a, g in districts])
    retailers["tract"] = tix.lookup_many(retailers["lon"], retailers["lat"])
    retailers["district"] = dix.lookup_many(retailers["lon"], retailers["lat"])
    non_local = retailers["type"].fillna("").str.upper().isin(NON_LOCAL_TYPES)
    retailers.loc[non_local, ["tract", "district"]] = None
    liquor["tract"] = tix.lookup_many(liquor["lon"], liquor["lat"])

    cw = crosswalk(aid, state, tiger_names)
    CACHE.mkdir(parents=True, exist_ok=True)
    cw.to_csv(CACHE / "district_crosswalk.csv", index=False)
    year = int(min(aid["year"].max(), state["year"].max()))

    t = tract_table(retailers, liquor, acs_rows)
    t["county"] = t.index.str.slice(2, 5)
    nyc_t = t[t["county"].isin(geo.NYC_COUNTIES)]
    summary = {
        "meta": meta, "acs_vintage": acs.VINTAGE, "annual_report": ANNUAL_REPORT,
        "education_share": EDUCATION_SHARE, "education_share_note": EDUCATION_SHARE_NOTE,
        "comptroller_1998": COMPTROLLER_1998, "formula_sentence": FORMULA_SENTENCE,
        "statewide_sales": {"total": float(retailers["total_sales"].sum()), "draw": float(retailers["draw_sales"].sum()),
                            "instant": float(retailers["instant_settled"].sum()),
                            "by_game": {g: float(retailers[g].sum()) for g in EDUCATION_SHARE if g in retailers}},
        "retailers_located": {"total": int(len(retailers)), "in_tract": int(retailers["tract"].notna().sum()),
                              "in_district": int(retailers["district"].notna().sum()),
                              "non_local": {"agents": int(non_local.sum()),
                                            "sales": float(retailers.loc[non_local, "total_sales"].sum()),
                                            "types": sorted(NON_LOCAL_TYPES)}},
        "who_buys": {"state": by_quintile(t, "New York State"), "nyc": by_quintile(nyc_t, "New York City")},
        "audit": audit_series(aid, state),
        "aid_share": aid_share_by_district(aid, state, cw, year),
        "flow": district_flow(retailers, aid, cw, acs_rows, tiger_names, year),
        "overlap": overlap(retailers, liquor),
        "crosswalk": {"aid_names": int(len(cw)), "by_aid_match": cw["aid_match"].value_counts().to_dict(),
                      "by_geo_match": cw["geo_match"].value_counts().to_dict()},
        "min_adults": MIN_ADULTS,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    _json(_clean(summary), OUT / "summary.json")
    _write_map_files(tracts, nyc_t, retailers, liquor, districts, summary["flow"])
    return summary


def _write_map_files(tracts, nyc_t, retailers, liquor, districts, flow):
    props = nyc_t.to_dict("index")
    feats = []
    for a, g in tracts:
        gid = a["GEOID"]
        if gid not in props or a["ALAND"] == 0:
            continue
        p = props[gid]
        adults = p.get("adults") or 0
        def r(x, nd=0):
            return None if x is None or (isinstance(x, float) and not math.isfinite(x)) else round(float(x), nd)
        feats.append(({"id": gid, "b": geo.NYC_COUNTIES[gid[2:5]], "n": a["NAME"], "ad": r(adults),
                       "pov": r(p.get("poverty_rate"), 4), "inc": r(p.get("median_income")),
                       "home": r(p.get("median_home_value")), "s": r(p.get("total_sales")),
                       "dr": r(p.get("draw_sales")), "ig": r(p.get("instant_settled")),
                       "spa": r(p["total_sales"] / adults, 1) if adults >= MIN_ADULTS else None,
                       "nr": int(p.get("n_retailers") or 0), "nl": int(p.get("n_liquor_stores") or 0)}, g))
    _json(geo.to_geojson(feats, tolerance=0.00015, nd=5), OUT / "nyc_tracts.geojson")
    _json(nyc_alcohol_counts(liquor, {f[0]["id"] for f in feats}), OUT / "nyc_alcohol_counts.json")
    csd = geo.nyc_community_districts()
    _json(geo.to_geojson(csd, tolerance=0.0003, nd=5), OUT / "nyc_school_districts.geojson")
    nyc_r = retailers[retailers["tract"].fillna("").str.slice(2, 5).isin(geo.NYC_COUNTIES)]   # non-local agents have no tract
    nyc_l = liquor[liquor["tract"].fillna("").str.slice(2, 5).isin(geo.NYC_COUNTIES) & liquor["liquor_store"]]
    _json({"fields": ["lon", "lat", "sales", "type", "name"],
           "retailers": [[round(x, 5), round(y, 5), round(s), ty, nm] for x, y, s, ty, nm in
                         zip(nyc_r.lon, nyc_r.lat, nyc_r.total_sales, nyc_r.type.fillna(""), nyc_r.name.fillna(""))],
           "liquor_stores": [[round(x, 5), round(y, 5)] for x, y in zip(nyc_l.lon, nyc_l.lat)]},
          OUT / "nyc_points.json")


def nyc_alcohol_counts(liquor: pd.DataFrame, tract_ids: set[str]) -> dict[str, int]:
    """Licensed off-premises retail records located in the displayed tracts."""
    counts = liquor.loc[liquor["tract"].isin(tract_ids), "tract"].value_counts()
    return {k: int(counts[k]) for k in sorted(counts.index)}


MONEY_START, MONEY_END = "<!-- money:start -->", "<!-- money:end -->"


def findings_markdown(s: dict) -> str:
    st, ny = s["who_buys"]["state"]["quintiles"], s["who_buys"]["nyc"]["quintiles"]
    a, sh, f = s["audit"], s["aid_share"], s["flow"]
    fit, fell = a["offset_fit"], a["lottery_fell"]
    up = sum(1 for d in fell if d["d_other"] > 0)
    fq = f["quintiles"]
    n = f["nyc"] or {}
    yr = lambda y: f"{y}–{str(y + 1)[2:]}"
    lines = [
        f"- **Where tickets are sold.** Retailer sales divided by estimated aggregate household income are **{st[4]['share_of_income']:.2%}** in the highest-poverty fifth of "
        f"eligible New York census tracts vs **{st[0]['share_of_income']:.2%}** in the lowest-poverty fifth "
        f"(NYC: {ny[4]['share_of_income']:.2%} vs {ny[0]['share_of_income']:.2%}). Per adult: ${st[4]['sales_per_adult']:,.0f} vs "
        f"${st[0]['sales_per_adult']:,.0f}. Sales window {s['meta']['sales_window'][0]} to {s['meta']['sales_window'][1]}; "
        f"sales are counted where tickets are sold, not where buyers live. This is not household spending.",
        f"- **Retailers vs liquor stores.** {st[4]['retailers_per_10k']:.1f} lottery retailers per 10,000 adults in the poorest "
        f"fifth vs {st[0]['retailers_per_10k']:.1f} in the richest; liquor stores {st[4]['liquor_per_10k']:.1f} vs "
        f"{st[0]['liquor_per_10k']:.1f}. {s['overlap']['any_alcohol']:.0%} of lottery retailers are within "
        f"{s['overlap']['radius_m']:.0f} m of an off-premises alcohol licence.",
        f"- **School-funding audit.** Lottery aid rose from ${a['first']['lottery_aid'] / 1e9:.2f}B ({yr(a['first']['year'])}) to "
        f"${a['last']['lottery_aid'] / 1e9:.2f}B ({yr(a['last']['year'])}) while its share of formula aid fell from "
        f"{a['first']['share']:.1%} to {a['last']['share']:.1%}. In {up} of the {len(fell)} years lottery aid fell, the rest of "
        f"school aid rose anyway. Fitted offset: {'−' if fit['slope'] < 0 else '+'}${abs(fit['slope']):.2f} of other aid per $1 of "
        f"lottery aid (95% interval {fit['slope_ci95'][0]:.2f} to {fit['slope_ci95'][1]:.2f}). This is descriptive, not a causal effect.",
        f"- **Lottery aid is a slice of formula aid.** In {yr(sh['year'])} it was {sh['statewide_share']:.1%} of formula aid "
        f"statewide and between {sh['quantiles']['0.25']:.1%} and {sh['quantiles']['0.75']:.1%} for the middle half of matched districts.",
        f"- **Allocations versus modeled sales revenue.** Outside NYC, the highest-poverty fifth of analyzed districts show ${fq[-1]['aid_per_edu_dollar']:.2f} "
        f"of recorded lottery aid per $1 of modeled education revenue from local stores; the lowest-poverty fifth ${fq[0]['aid_per_edu_dollar']:.2f}. These amounts cover different periods and do not trace local dollars. "
        + ("NYC is one unit for this state-aid comparison, not 32 community districts."
           if n else ""),
    ]
    return "\n".join(lines)


def write_findings(readme: Path, summary: dict) -> None:
    text = readme.read_text()
    if MONEY_START not in text or MONEY_END not in text:
        return
    head, rest = text.split(MONEY_START, 1)
    _, tail = rest.split(MONEY_END, 1)
    readme.write_text(f"{head}{MONEY_START}\n{findings_markdown(summary)}\n{MONEY_END}{tail}")


def main(argv=None) -> int:
    s = build()
    w = s["who_buys"]
    print("sales per adult by poverty quintile (state):", [round(q["sales_per_adult"]) for q in w["state"]["quintiles"]])
    print("sales per adult by poverty quintile (NYC):", [round(q["sales_per_adult"]) for q in w["nyc"]["quintiles"]])
    print("aid share:", s["aid_share"]["statewide_share"], s["aid_share"]["quantiles"])
    print("offset fit:", s["audit"]["offset_fit"])
    print("flow quintiles:", s["flow"]["quintiles"])
    print("overlap:", s["overlap"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
