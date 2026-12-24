"""Synthetic benchmark and rendered sales-copy regression checks."""
import pandas as pd

from lottery import sales
from test_archive_js import run


def test_benchmark_never_inherits_a_larger_draw_scope_or_counts_add_ons():
    winners = pd.DataFrame([
        {"game": "powerball", "draw_date": "2026-10-26", "scope": scope,
         "tier": tier, "winners": (i + 1) * scale}
        for scope, scale in (("TX", 10), ("national", 200))
        for i, tier in enumerate(sales.tier_probabilities("powerball"))
    ])
    estimates = sales.from_winner_counts("powerball", winners)
    benchmark = pd.DataFrame([{
        "game": "powerball", "period_start": "2026-10-26", "period_end": "2026-10-26",
        "scope": "TX", "sales_dollars": 20_000, "expected_draws": 1, "base_play_only": True,
    }])
    comparison = sales.compare_with_official(estimates, benchmark)
    assert comparison["scope"].tolist() == ["TX"]
    assert comparison["official_tickets"].tolist() == [10_000]
    assert comparison["estimated_tickets"].tolist() == estimates.query("scope == 'TX'")["tickets"].tolist()
    assert sales.compare_with_official(estimates.query("scope == 'national'"), benchmark).empty
    assert sales.compare_with_official(estimates, benchmark.assign(base_play_only=False)).empty


def test_sales_view_explains_model_limit_without_plotting_a_national_benchmark():
    html = run("""const el = {};
      const page = require("./docs/js/nygames.js").NYGames;
      page.salesTab(el, {sales: {...require("./docs/data/sales.json"), ny: null}, games: require("./docs/data/games.json")});
      console.log(JSON.stringify(el.innerHTML));""")
    assert "not verified real-world error" in html
    assert "No matching reported national per-draw sales" in html
    assert "Same-scope validation" not in html
