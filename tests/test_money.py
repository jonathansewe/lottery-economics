"""v3: geography, ACS parsing, retailer-sales tidying, district name matching, audit maths."""

from datetime import date

import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box

from lottery import acs, geo, money, retail


# ---------------------------------------------------------------- ACS
def test_acs_parse_keeps_ny_tracts_and_districts_and_drops_sentinels():
    lines = [
        "GEO_ID|B25077_E001|B25077_M001",
        "0100000US|303400|362",                      # nation: dropped
        "1400000US06001400100|900000|1",              # California tract: dropped
        "1400000US36061000100|-666666666|-222222222",  # NY tract, suppressed -> None
        "1400000US36061000202|700100|131212",
        "9700000US3620580|751700|5000",
    ]
    out = acs.parse_table(lines, ["B25077_E001"])
    assert set(out) == {"1400000US36061000100", "1400000US36061000202", "9700000US3620580"}
    assert out["1400000US36061000100"]["B25077_E001"] is None
    assert out["1400000US36061000202"]["B25077_E001"] == 700100
    assert acs.geoid("1400000US36061000202") == "36061000202"
    assert acs._level("9700000US3620580") == "unsd"


# ---------------------------------------------------------------- geometry
def test_point_index_assigns_points_and_misses_outside():
    idx = geo.PointIndex([("A", box(0, 0, 1, 1)), ("B", box(1.5, 0, 2.5, 1))])
    assert idx.lookup(0.5, 0.5) == "A"
    assert idx.lookup(2.0, 0.5) == "B"
    assert idx.lookup(1.25, 0.5) is None
    assert idx.lookup(None, 0.5) is None
    assert idx.lookup(float("nan"), 0.5) is None


def test_geojson_rings_are_clockwise_for_d3():
    fc = geo.to_geojson([({}, box(0, 0, 1, 1))], tolerance=0.0)
    ring = fc["features"][0]["geometry"]["coordinates"][0]
    signed = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:]))
    assert signed < 0   # negative shoelace sum = clockwise


def test_geojson_is_simplified_and_rounded():
    fc = geo.to_geojson([({"id": "x"}, box(0.123456789, 0, 1, 1))], tolerance=0.0, nd=3)
    ring = fc["features"][0]["geometry"]["coordinates"][0]
    assert all(len(str(c).split(".")[-1]) <= 3 for pt in ring for c in pt)


# ---------------------------------------------------------------- retail
def test_sales_window_is_last_twelve_full_months():
    assert retail.sales_window(date(2026, 12, 8)) == (date(2025, 12, 1), date(2026, 12, 1))
    assert retail.sales_window(date(2026, 1, 31)) == (date(2025, 1, 1), date(2026, 1, 1))


def test_tidy_sales_groups_games_and_separates_prizes_from_sales():
    row = {c: "0" for c in retail.SALES_COLUMNS + retail.OUTFLOW_COLUMNS}
    row.update(agtno="7", numbers_day="10", numbers_eve="5", powerball="20", powerplay="2",
               draw_paid="999", ig_settles="100", ig_paid="50", days="365")
    out = retail.tidy_sales(pd.DataFrame([row])).iloc[0]
    assert out["numbers"] == 15 and out["powerball"] == 22
    assert out["draw_sales"] == 37                      # prizes paid are NOT sales
    assert out["instant_settled"] == 100 and out["total_sales"] == 137
    assert out["prizes_cashed"] == 1049


def test_tidy_sales_rejects_missing_agent_column():
    with pytest.raises(retail.RetailError):
        retail.tidy_sales(pd.DataFrame([{"numbers_day": "1"}]))


def test_tidy_info_keeps_latest_record_per_agent():
    recs = [
        {"agtno": "1", "busnm": "OLD", "last_day": "2026-01-01T00:00:00.000",
         "georeference": {"type": "Point", "coordinates": [-73.9, 40.7]}},
        {"agtno": "1", "busnm": "NEW", "last_day": "2026-06-01T00:00:00.000",
         "georeference": {"type": "Point", "coordinates": [-73.8, 40.6]}},
        {"agtno": "2", "busnm": "NOGEO", "last_day": "2026-06-01T00:00:00.000"},
    ]
    df = retail.tidy_info(recs).set_index("agtno")
    assert df.loc["1", "name"] == "NEW" and df.loc["1", "lon"] == -73.8
    assert pd.isna(df.loc["2", "lon"])


# ---------------------------------------------------------------- name matching
@pytest.mark.parametrize("a,b", [
    ("ALLEGANY-LIMES", "Allegany - Limestone"),
    ("Albany City School District", "Albany"),
    ("S. HUNTINGTON", "South Huntington"),
    ("East Ramapo Central School District (Spring Valley)", "East Ramapo (Spring Valley)"),
])
def test_name_key_normalises(a, b):
    ka, kb = money.name_key(a), money.name_key(b)
    assert kb.startswith(ka) or ka == kb


def test_match_names_never_pairs_different_districts():
    cands = ["Huntington", "South Huntington", "East Ramapo (Spring Valley)", "Ramapo (Suffern)"]
    m = money.match_names(["S. HUNTINGTON", "HUNTINGTON"], cands, fuzzy=True)
    assert m["S. HUNTINGTON"][0] == "South Huntington"
    assert m["HUNTINGTON"][0] == "Huntington"
    # without fuzzy matching, a name with no exact/prefix partner stays unmatched
    assert "Suffern" not in money.match_names(["Suffern"], cands, fuzzy=False)


def test_match_names_prefix_requires_unique_candidate():
    m = money.match_names(["VALLEY STR"], ["Valley Stream 13", "Valley Stream 24"], fuzzy=False)
    assert m == {}


# ---------------------------------------------------------------- statistics
def test_weighted_quintiles_split_people_not_rows():
    df = pd.DataFrame({"pov": [0.01, 0.02, 0.03, 0.5], "w": [100, 100, 100, 300]})
    q = money.weighted_quintiles(df, "pov", "w", n=2)
    assert list(q) == [1, 1, 1, 2]


def test_education_generated_uses_per_game_shares():
    df = pd.DataFrame({"numbers": [100.0], "powerball": [100.0], "quick_draw": [100.0], "instant_settled": [100.0]})
    assert money.education_generated(df).iloc[0] == pytest.approx(50.5 + 40.5 + 30.5 + 21.6)


def test_annual_report_split_sums_to_one():
    assert sum(s["share"] for s in money.ANNUAL_REPORT["split"]) == pytest.approx(1.0)


def test_audit_offset_slope_detects_pure_substitution():
    """If total aid is set first and lottery money only changes which pot pays,
    other aid falls one-for-one when lottery aid rises: slope -1."""
    rng = np.random.default_rng(0)
    years = list(range(2002, 2026))
    total = np.linspace(14e9, 37e9, len(years))
    lottery = 3e9 + rng.normal(0, 3e8, len(years))
    aid = pd.DataFrame({"year": years, "lottery_aid": lottery})
    state = pd.DataFrame({"year": years, "formula_aid": total})
    a = money.audit_series(aid, state)
    assert a["offset_fit"]["slope"] == pytest.approx(-1.0, abs=1e-6)
    assert len(a["deltas"]) == len(years) - 1


def test_audit_skips_non_consecutive_years():
    aid = pd.DataFrame({"year": [2009, 2011, 2012], "lottery_aid": [1.0, 2.0, 3.0]})
    state = pd.DataFrame({"year": [2009, 2011, 2012], "formula_aid": [10.0, 11.0, 13.0]})
    d = money.audit_series(aid, state)["deltas"]
    assert [x["year"] for x in d] == [2012]



def test_statewide_daily_sales_shapes_rows(monkeypatch):
    seen = {}

    def fake_soql(dataset, query, session=None):
        seen["dataset"], seen["query"] = dataset, query
        return [{"bus_day": "2026-01-02T00:00:00.000", "powerball": "120.5", "reports": "11000"},
                {"bus_day": "2026-01-01T00:00:00.000", "mega": "7", "reports": "10999"}]
    monkeypatch.setattr(retail, "soql", fake_soql)
    df = retail.statewide_daily_sales()
    assert seen["dataset"] == retail.SALES_ID and "GROUP BY bus_day" in seen["query"]
    assert df["bus_day"].tolist() == ["2026-01-02", "2026-01-01"]
    assert df.loc[0, "powerball"] == 120.5 and df.loc[0, "mega"] == 0.0 and df.loc[1, "mega"] == 7.0
    assert df["reports"].tolist() == [11000, 10999]
    assert set(retail.SALES_COLUMNS) <= set(df.columns)


def test_school_year_audit_reconciles_saved_source_tables():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    snapshot = json.loads((root / "docs/data/money/summary.json").read_text())
    src = root / "data/money"
    lottery_aid = pd.read_csv(src / "lottery_aid.csv")
    formula_aid = pd.read_csv(src / "state_aid.csv")
    rebuilt = money.audit_series(lottery_aid, formula_aid)
    assert len(rebuilt["series"]) == len(snapshot["audit"]["series"])
    for actual, shown in zip(rebuilt["series"], snapshot["audit"]["series"]):
        assert actual == pytest.approx(shown)
    for row in rebuilt["series"]:
        assert row["other_aid"] + row["lottery_aid"] == pytest.approx(row["formula_aid"])
    assert snapshot["aid_share"]["matched_aid_share"] <= 1


def test_fiscal_ledger_does_not_merge_receipts_and_spending_or_infer_buyer_location():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    page = (root / "docs/index.html").read_text()
    js = (root / "docs/js/money.js").read_text()
    assert "$2.523 billion from traditional lottery and $1.080 billion" in page
    assert "$2.807 billion in Lottery Aid and $1.096 billion in VLT Lottery Aid" in page
    assert "$35.290 billion in State Operating Funds school aid" in page
    assert "fy26fp-en.pdf#page=106" in page and "fy26fp-en.pdf#page=172" in page
    assert "not a measure of missing money" in page
    assert "This is not the share of income residents spent on tickets" in page
    assert "does not establish a causal effect" in js
    assert "retailer sales" in js.lower() and "up to, but not including" in js


def test_displayed_nyc_map_layers_reconcile():
    import json
    from pathlib import Path

    layer_path = Path(__file__).resolve().parents[1] / "docs/data/money"
    read = lambda f: json.loads((layer_path / f).read_text())
    tracts = [f["properties"] for f in read("nyc_tracts.geojson")["features"]]
    districts = [f["properties"]["district"] for f in read("nyc_school_districts.geojson")["features"]]
    points = read("nyc_points.json")
    licenses = read("nyc_alcohol_counts.json")
    assert len(tracts) == len({t["id"] for t in tracts}) > 0
    assert set(districts) == {str(n) for n in range(1, 33)}
    assert sum(t["nr"] for t in tracts) == len(points["retailers"]) > 0
    assert sum(t["nl"] for t in tracts) == len(points["liquor_stores"]) > 0
    # Tracts and retailer points are rounded separately to whole dollars.
    assert abs(sum(t["s"] for t in tracts) - sum(p[2] for p in points["retailers"])) <= (
        len(tracts) + len(points["retailers"])
    ) / 2
    assert set(licenses) <= {t["id"] for t in tracts}
    assert all(type(v) is int and v > 0 for v in licenses.values())
    assert all(licenses.get(t["id"], 0) >= t["nl"] for t in tracts)
    assert sum(licenses.values()) >= len(points["liquor_stores"])


def test_off_premise_counts_include_each_license_row_for_displayed_tracts():
    rows = pd.DataFrame({"tract": ["NY2", "NY1", "NY1", "NY3", None],
                         "liquor_store": [True, False, True, False, False]})
    assert money.nyc_alcohol_counts(rows, {"NY1", "NY2", "NY4"}) == {"NY1": 2, "NY2": 1}
