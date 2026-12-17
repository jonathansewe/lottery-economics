"""Sales estimator tests on synthetic draws where the true ticket count is known."""

from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from lottery import sales


def test_tier_keys_cover_lotto_and_take5():
    assert set(sales.tier_probabilities("ny_lotto")) == {"6+0", "5+1", "5+0", "4", "3"}
    assert set(sales.tier_probabilities("take5")) == {"5", "4", "3", "2"}
    assert len(sales.tier_probabilities("powerball")) == 9


def test_winner_count_estimator_is_unbiased_and_ci_covers():
    rng = np.random.default_rng(0)
    probs = sales.tier_probabilities("powerball")
    true_n = 12_000_000
    rows = []
    for i in range(400):
        d = (date(2024, 1, 1) + timedelta(days=i)).isoformat()
        for tier, p in probs.items():
            rows.append({"game": "powerball", "draw_date": d, "scope": "national",
                         "tier": tier, "winners": rng.poisson(true_n * p)})
    est = sales.from_winner_counts("powerball", pd.DataFrame(rows))
    assert est["tickets"].mean() == pytest.approx(true_n, rel=0.002)
    covered = ((est["ci_low"] <= true_n) & (true_n <= est["ci_high"])).mean()
    assert covered == pytest.approx(0.95, abs=0.03)
    assert set(est["scope"]) == {"national"}


def test_unknown_tier_raises():
    df = pd.DataFrame([{"game": "take5", "draw_date": "2024-01-01", "scope": "NY", "tier": "6", "winners": 1}])
    with pytest.raises(ValueError, match="unknown tiers"):
        sales.from_winner_counts("take5", df)


def test_jackpot_growth_recovers_sales_and_skips_resets():
    share = sales.JACKPOT_SHARE_OF_SALES["ny_lotto"][0]
    price = 0.5
    true_plays = [4e6, 5e6, 6e6]
    cash, rows = 1e6, []
    for i, n in enumerate([None] + true_plays):
        if n is not None:
            cash += n * price * share
        rows.append({"game": "ny_lotto", "draw_date": f"2024-01-0{i + 1}", "jackpot_cash": cash,
                     "jackpot_won": "no"})
    rows.append({"game": "ny_lotto", "draw_date": "2024-01-05", "jackpot_cash": cash, "jackpot_won": "yes"})
    rows.append({"game": "ny_lotto", "draw_date": "2024-01-06", "jackpot_cash": 1e6, "jackpot_won": "no"})
    est = sales.from_jackpot_growth("ny_lotto", pd.DataFrame(rows))
    assert est["tickets"].tolist() == pytest.approx(true_plays)  # zero growth and the reset are skipped
    assert set(est["scope"]) == {"NY"}


def test_jackpot_growth_disabled_without_verified_share():
    df = pd.DataFrame([{"game": "powerball", "draw_date": "2024-01-01", "jackpot_cash": 1e8, "jackpot_won": "no"},
                       {"game": "powerball", "draw_date": "2024-01-03", "jackpot_cash": 1.2e8, "jackpot_won": "no"}])
    assert sales.from_jackpot_growth("powerball", df).empty
    assert sales.JACKPOT_SHARE_OF_SALES["powerball"][1] is False


def test_comparison_and_mape():
    est = pd.DataFrame([
        {"game": "take5", "draw_date": "2024-01-01", "method": "winner_counts", "scope": "NY", "tickets": 1.1e6},
        {"game": "take5", "draw_date": "2024-01-02", "method": "winner_counts", "scope": "NY", "tickets": 0.9e6},
        {"game": "take5", "draw_date": "2024-02-01", "method": "winner_counts", "scope": "NY", "tickets": 1.0e6},
    ])
    off = pd.DataFrame([{"game": "take5", "period_start": "2024-01-01", "period_end": "2024-01-31",
                         "scope": "NY", "sales_dollars": 2.5e6, "expected_draws": 2, "base_play_only": "yes"}])
    comp = sales.compare_with_official(est, off)
    assert comp.iloc[0]["draws_estimated"] == 2
    assert comp.iloc[0]["error_pct"] == pytest.approx(-20.0)
    assert sales.mape(comp) == {"take5/winner_counts": pytest.approx(20.0)}
    assert sales.compare_with_official(est, off.assign(expected_draws=3)).empty
    assert sales.compare_with_official(est, off.assign(scope="national")).empty
    assert sales.compare_with_official(est, off.assign(base_play_only="no")).empty
    cross_era = off.assign(game="mega_millions", scope="national",
                           period_start="2025-04-04", period_end="2025-04-08")
    cross_est = est.iloc[:2].assign(game="mega_millions", scope="national",
                                   draw_date=["2025-04-04", "2025-04-08"])
    assert sales.compare_with_official(cross_est, cross_era).empty


def test_published_powerball_examples_remain_national_not_ny_sales():
    report = sales.report(ny_daily=sales.SALES_DIR / "missing.csv")
    rows = report["estimates"]
    assert [r["draw_date"] for r in rows] == ["2026-10-26", "2026-10-28", "2026-10-31"]
    assert all(r["scope"] == "national" and r["method"] == "winner_counts" for r in rows)
    assert rows[0]["tickets"] == pytest.approx(634542 / sum(sales.tier_probabilities("powerball").values()))
    assert all(r["draw_date"] in r["source_url"] for r in rows)
    assert report["comparisons"] == []



def test_report_on_empty_templates(tmp_path):
    sales.ensure_templates(tmp_path)
    rep = sales.report(tmp_path)
    assert rep["available"] is False and rep["estimates"] == []
    assert rep["scope"]["powerball"] == "national"
    assert rep["shares"]["take5"]["share"] == pytest.approx(0.10)


def test_mega_millions_plays_priced_by_the_next_draw(tmp_path):
    # Last $2 draw 2025-04-04 (Fri); first $5 draw 2025-04-08 (Tue). Tickets sold on the 5th-7th
    # are for the 8th, so they are $5 even though rules.py dates the old era to the 7th.
    draws = tmp_path / "mm.csv"
    draws.write_text("draw_date\n2025-04-01\n2025-04-04\n2025-04-08\n2025-04-11\n")
    days = pd.Series(["2025-04-03", "2025-04-04", "2025-04-05", "2025-04-07", "2025-04-08"])
    assert sales.play_prices("mega_millions", days, draws).tolist() == [2.0, 2.0, 5.0, 5.0, 5.0]


def _daily(tmp_path, rows):
    cols = ["bus_day", "reports"] + [c for base, extra, _ in sales.NY_SALES_GAMES.values() for c in base + extra]
    df = pd.DataFrame([{c: 0.0 for c in cols} | r for r in rows])
    path = tmp_path / "ny_sales_daily.csv"
    df.to_csv(path, index=False)
    return path


def test_ny_actual_monthly_totals_plays_and_partial_month(tmp_path):
    path = _daily(tmp_path, [
        {"bus_day": "2026-01-15", "powerball": 200.0, "powerplay": 50.0, "lotto": 10.0, "win4_day": 30.0},
        {"bus_day": "2026-01-31", "powerball": 100.0},
        {"bus_day": "2026-02-10", "powerball": 20.0},          # February is incomplete (data ends the 10th)
    ])
    r = sales.ny_actual(path)
    assert r["available"] and r["months"] == ["2026-01", "2026-02"] and r["partial_month"] == "2026-02"
    pb = r["monthly"]["powerball"]
    assert pb["sales"] == [300.0, 20.0] and pb["extra"] == [50.0, 0.0] and pb["plays"] == [150.0, 10.0]  # $2 a play
    assert r["monthly"]["ny_lotto"]["plays"][0] == 20.0                   # $1 buys two $0.50 plays
    assert r["monthly"]["win4"]["plays"] is None and r["games"]["win4"]["why_no_plays"]
    rows = {x["game"]: x for x in r["last12"]["rows"]}                    # only complete months count
    assert r["last12"]["from"] == r["last12"]["to"] == "2026-01"
    assert rows["powerball"]["total"] == 350.0 and rows["powerball"]["plays"] == 150.0
    assert abs(sum(x["share"] for x in r["last12"]["rows"]) - 1) < 1e-9


def test_ny_actual_missing_file_is_unavailable_not_faked(tmp_path):
    r = sales.ny_actual(tmp_path / "nope.csv")
    assert r == {"available": False, "source": sales.NY_SALES_SOURCE}
