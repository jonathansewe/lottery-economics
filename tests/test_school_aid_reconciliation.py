"""Independently reconcile the named school-aid measures and NYC identifier."""
import json
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "data" / "money"
PUBLIC = ROOT / "docs" / "data" / "money"


def test_released_school_aid_coverage_and_citywide_row():
    aid = pd.read_csv(INPUTS / "lottery_aid.csv", dtype={"lottery_aid": str})
    state = pd.read_csv(INPUTS / "state_aid.csv", dtype={"beds_code": str})
    walk = pd.read_csv(ROOT / "data" / "geo" / "district_crosswalk.csv",
                       dtype={"beds_code": str, "geoid": str})
    report = json.loads((PUBLIC / "summary.json").read_text())
    years = sorted(set(aid.year) & set(state.year))
    assert [r["year"] for r in report["audit"]["series"]] == years
    assert set(aid.year) - set(state.year) == {2010}

    y = years[-1]
    lottery = aid[aid.year == y].merge(walk, on=["county", "school_district"],
                                      how="left", validate="one_to_one")
    formula = state[state.year == y]
    full = lottery.merge(formula[["beds_code", "formula_aid"]],
                         on="beds_code", how="left", validate="many_to_one")
    total = sum(map(Decimal, lottery.lottery_aid))
    usable = full[full.formula_aid > 0]
    matched = sum(map(Decimal, usable.lottery_aid))
    assert float(total) == pytest.approx(report["audit"]["last"]["lottery_aid"])
    assert formula.formula_aid.sum() == report["audit"]["last"]["formula_aid"]
    assert usable.beds_code.nunique() == report["aid_share"]["n"]
    assert float(matched / total) == pytest.approx(report["aid_share"]["matched_aid_share"])
    assert float(total - matched) < report["flow"]["unmatched_aid"]

    nyc = full[full.beds_code == "300000"]
    assert nyc.school_district.tolist() == ["New York City"]
    assert nyc.geoid.tolist() == ["3620580"]
    assert float(nyc.iloc[0].lottery_aid) == pytest.approx(report["flow"]["nyc"]["lottery_aid"])


def test_ledger_explains_fiscal_and_school_years_separately():
    html = (ROOT / "docs" / "index.html").read_text()
    assert "fiscal figures above cover April to March" in html
    assert "July-to-June school-year allocations" in html
    assert "2010–11 has lottery allocations but no matching formula-aid record" in html
    assert "one state aid district, not 32 separate allocations" in html
