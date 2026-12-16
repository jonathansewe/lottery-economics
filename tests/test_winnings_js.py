"""The 'You won' role-play's money engine (docs/js/winnings.js), checked from Python."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

JS = Path(__file__).resolve().parent.parent / "docs" / "js" / "winnings.js"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def run(expr: str):
    script = f"const w = require({json.dumps(str(JS))}); console.log(JSON.stringify({expr}));"
    return json.loads(subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout)


BASE = dict(advertised=1e8, payout="lump", cashRatio=0.42, taxRate=0.5, debt=0, home=0, giftShare=0,
            spend=0, income=0, invest="cash")


def test_annuity_payments_sum_to_advertised():
    first = run("w.firstAnnuityPayment(1e9)")
    assert sum(first * 1.05 ** k for k in range(30)) == pytest.approx(1e9, rel=1e-12)
    assert first == pytest.approx(1e9 * 0.05 / (1.05 ** 30 - 1))


def test_lump_sum_untouched_in_cash_keeps_its_value():
    r = run(f"w.simulate({json.dumps(BASE)})")
    assert r["takeHome"] == pytest.approx(1e8 * 0.42 * 0.5)
    assert r["final"] == pytest.approx(r["takeHome"])
    assert r["brokeYear"] is None and len(r["series"]) == 31


def test_spending_more_than_you_have_goes_broke_in_the_right_year():
    p = dict(BASE, advertised=1e6, cashRatio=1.0, taxRate=0.0, spend=300_000)
    r = run(f"w.simulate({json.dumps(p)})")
    assert r["brokeYear"] == 4      # 1,000,000 - 3 x 300,000 = 100,000 left; year 4 goes negative


def test_annuity_gross_in_todays_dollars_is_below_advertised():
    p = dict(BASE, payout="annuity", taxRate=0.0)
    r = run(f"w.simulate({json.dumps(p)})")
    assert r["payments"] == 30
    # 5% raises deflated by 2.5% inflation: worth less than the billboard in today's money
    assert 0.6e8 < r["gross"] < 1e8


def test_gifts_and_home_are_taken_from_take_home():
    p = dict(BASE, cashRatio=1.0, taxRate=0.0, giftShare=0.1, home=1e6)
    r = run(f"w.simulate({json.dumps(p)})")
    assert r["gifts"] == pytest.approx(1e7)
    carry = 1e6 * 0.025 * 30
    assert r["final"] == pytest.approx(1e8 - 1e7 - 1e6 - carry)


HEAVY = dict(payout="annuity", cashRatio=0.421, taxRate=0.51776, debt=250_000, home=4_000_000,
             giftShare=0.3, spend=2_000_000, income=0, invest="stocks")


def test_outcome_recovered_is_not_reported_as_broke():
    # $500M annuity, heaviest choices: early payments are small, so the balance dips below zero,
    # then the 5%-a-year growth in payments pulls it back above zero. That is "recovered", not "broke".
    o = run(f"w.outcome(w.simulate({json.dumps(dict(HEAVY, advertised=5e8))}))")
    assert o["kind"] == "recovered"
    assert o["brokeYear"] == 1 and o["lastDebtYear"] > o["brokeYear"] and o["final"] > 0


def test_outcome_broke_and_ok():
    broke = run(f"w.outcome(w.simulate({json.dumps(dict(HEAVY, advertised=2e7))}))")
    assert broke["kind"] == "broke" and broke["final"] < 0
    ok = run(f"w.outcome(w.simulate({json.dumps(BASE)}))")
    assert ok == {"kind": "ok", "brokeYear": None, "lastDebtYear": None, "final": ok["final"]}


def test_published_powerball_example_rounding_and_disclosures():
    html = (JS.parents[1] / "index.html").read_text()
    # Published NY case: $256M annuity and $123.5M cash. Formerly, role-play
    # assumed ~42% cash; this side-by-side must not confuse it with that model.
    first = run("w.firstAnnuityPayment(256e6)")
    assert f"${first / 1e6:.2f} million in the first payment" in html
    assert f"${123.5 * 0.24:.2f} million under the example assumptions" in html
    assert f"${round(first * 0.24, -3):,.0f} on the first payment alone" in html
    assert "Withholding is a prepayment, not your final tax" in html
    assert "tickets sold outside NY" in html
    assert "Yonkers can have separate rules" in html
    assert "Home-state tax and any credits depend on that state" in html
    assert "not when a single installment exceeds that amount" in html
