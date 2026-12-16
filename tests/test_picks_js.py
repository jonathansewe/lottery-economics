"""The number generator's engine (docs/js/picks.js), checked from Python."""

import json
import shutil
import subprocess
from math import comb
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "docs" / "js" / "picks.js"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

PB = dict(pool=69, drawn=5, special_pool=26, bonus=False)
LOTTO = dict(pool=59, drawn=6, special_pool=59, bonus=True)
TAKE5 = dict(pool=39, drawn=5, special_pool=None, bonus=False)


def run(expr: str):
    script = f"const P = require({json.dumps(str(JS))}); console.log(JSON.stringify({expr}));"
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def tiers(game):
    g = json.loads((ROOT / "docs" / "data" / "games.json").read_text())[game]
    return g["odds"][g["current_era"]]["tiers"]


def test_sample_is_valid_and_uniform_enough():
    picks = run("Array.from({length: 4000}, (_, i) => P.sample(39, 5, P.seeded(i + 1)))")
    for p in picks:
        assert p == sorted(p) and len(set(p)) == 5 and 1 <= p[0] and p[-1] <= 39
    counts = [0] * 39
    for p in picks:
        for n in p:
            counts[n - 1] += 1
    expected = 4000 * 5 / 39               # ~513 per number
    assert max(abs(c - expected) for c in counts) < 6 * expected ** 0.5


def test_suggest_shapes_for_each_game_type():
    pb = run(f"P.suggest({json.dumps(PB)}, 'random', [], P.seeded(7))")
    assert len(pb["numbers"]) == 5 and 1 <= pb["special"] <= 26
    lotto = run(f"P.suggest({json.dumps(LOTTO)}, 'random', [], P.seeded(7))")
    assert len(lotto["numbers"]) == 6 and lotto["special"] is None      # bonus ball is never picked
    t5 = run(f"P.suggest({json.dumps(TAKE5)}, 'random', [], P.seeded(7))")
    assert len(t5["numbers"]) == 5 and t5["special"] is None


def test_uncommon_avoids_popular_patterns():
    picks = run(f"Array.from({{length: 300}}, (_, i) => P.suggest({json.dumps(PB)}, 'uncommon', [], P.seeded(i + 1)).numbers)")
    flags = run(f"{json.dumps(picks)}.map(p => P.popularPatterns(p, 69))")
    assert all(f == [] for f in flags)


def test_popular_patterns():
    assert run("P.popularPatterns([3, 9, 14, 22, 30], 69)") == ["birthdays"]
    assert "run" in run("P.popularPatterns([10, 11, 12, 40, 60], 69)")
    assert "evenly-spaced" in run("P.popularPatterns([7, 14, 21, 28, 35], 69)")
    assert run("P.popularPatterns([4, 17, 33, 52, 68], 69)") == []
    assert run("P.popularPatterns([1, 2, 3, 4, 5], 31)") == ["run"]          # birthdays only matter above 31


def test_hot_and_cold_use_history_counts():
    hist = [{"numbers": [1, 2, 3, 4, 5], "special": 9}, {"numbers": [1, 2, 3, 4, 6], "special": 9},
            {"numbers": [1, 2, 3, 7, 8], "special": 2}]
    hot = run(f"P.suggest({json.dumps(PB)}, 'hot', {json.dumps(hist)}, P.seeded(3))")
    assert hot["numbers"][:4] == [1, 2, 3, 4] and hot["special"] == 9 and hot["strategy"] == "hot"
    cold = run(f"P.suggest({json.dumps(PB)}, 'cold', {json.dumps(hist)}, P.seeded(3))")
    assert not set(cold["numbers"]) & {1, 2, 3, 4, 5, 6, 7, 8} and cold["special"] not in (9, 2)
    # No history: falls back to a random pick and says so.
    assert run(f"P.suggest({json.dumps(PB)}, 'hot', [], P.seeded(3))")["strategy"] == "random"


def test_match_counts_special_and_bonus():
    draw = {"numbers": [5, 10, 15, 20, 25], "special": 7}
    assert run(f"P.match({{numbers: [5, 10, 1, 2, 3], special: 7}}, {json.dumps(draw)}, {json.dumps(PB)})") == {"white": 2, "special": 1}
    lotto_draw = {"numbers": [1, 2, 3, 4, 5, 6], "special": 40}
    assert run(f"P.match({{numbers: [1, 2, 3, 4, 5, 40], special: null}}, {json.dumps(lotto_draw)}, {json.dumps(LOTTO)})") == {"white": 5, "special": 1}


def test_replay_totals_against_hand_count():
    t = tiers("powerball")
    ticket = {"numbers": [1, 2, 3, 4, 5], "special": 1}
    draws = [
        {"date": "2025-01-01", "numbers": [1, 2, 3, 40, 50], "special": 1},   # 3+1: $100
        {"date": "2025-01-04", "numbers": [10, 20, 30, 40, 50], "special": 1},  # 0+1: $4
        {"date": "2025-01-06", "numbers": [10, 20, 30, 40, 50], "special": 2},  # nothing
        {"date": "2025-01-08", "numbers": [1, 20, 30, 40, 50], "special": 9},   # 1+0: nothing
    ]
    r = run(f"P.replay({json.dumps(ticket)}, {json.dumps(draws)}, {json.dumps(PB)}, {json.dumps(t)}, {{price: 2}})")
    assert r["plays"] == 4 and r["spent"] == 8 and r["won"] == 104
    assert r["wins"] == {"3+1": 1, "0+1": 1} and r["best"]["value"] == 100 and r["jackpots"] == 0


def test_replay_wallet_runs_out_and_counts_jackpot_without_dollars():
    t = tiers("powerball")
    ticket = {"numbers": [1, 2, 3, 4, 5], "special": 1}
    miss = {"numbers": [10, 20, 30, 40, 50], "special": 2}
    draws = [dict(miss, date=f"2025-01-0{i}") for i in range(1, 7)]
    r = run(f"P.replay({json.dumps(ticket)}, {json.dumps(draws)}, {json.dumps(PB)}, {json.dumps(t)}, {{price: 2, budget: 5}})")
    assert r["plays"] == 2 and r["brokeOn"] == "2025-01-03" and r["balance"] == 1
    jack = [{"date": "2025-01-01", "numbers": [1, 2, 3, 4, 5], "special": 1}]
    r = run(f"P.replay({json.dumps(ticket)}, {json.dumps(jack)}, {json.dumps(PB)}, {json.dumps(t)}, {{price: 2}})")
    assert r["jackpots"] == 1 and r["won"] == 0


def test_mega_millions_builtin_multiplier_uses_its_average():
    g = json.loads((ROOT / "docs" / "data" / "games.json").read_text())["mega_millions"]
    dist = g["odds"][g["current_era"]]["multiplier"]
    mean = run(f"P.meanMultiplier({json.dumps(dist)})")
    assert mean == pytest.approx(sum(f * q for f, q in dist)) and mean == pytest.approx(3.0)
    spec = dict(pool=70, drawn=5, special_pool=24, bonus=False)
    draw = [{"date": "2025-05-01", "numbers": [1, 2, 3, 40, 50], "special": 9, "multiplier": None}]
    r = run(f"P.replay({{numbers: [1, 2, 3, 4, 5], special: 1}}, {json.dumps(draw)}, {json.dumps(spec)}, "
            f"{json.dumps(tiers('mega_millions'))}, {{price: 5, multiplier: {mean}}})")
    assert r["won"] == pytest.approx(10 * mean) and r["approx"] is True


def test_parimutuel_and_free_play_values():
    t5 = tiers("take5")
    vals = run(f"{json.dumps(t5)}.map(t => P.prizeValue(t, 1))")
    assert [v["value"] for v in vals] == [*[pytest.approx(t["typical_prize"]) for t in t5[:3]], 0]
    assert vals[3]["approx"] is False and all(v["approx"] for v in vals[:3])


def test_past_vs_true_odds():
    hist = [{"numbers": [1, 2, 3, 4, 5], "special": 1}, {"numbers": [1, 6, 7, 8, 9], "special": 2}]
    rows = run(f"P.pastVsTrue([1, 2, 69], {json.dumps(hist)}, 69, 5, 'white')")
    assert [r["count"] for r in rows] == [2, 1, 0]
    assert rows[0]["past"] == 1.0 and rows[0]["true"] == pytest.approx(5 / 69)


def test_walk_forward_on_fair_random_draws_matches_chance():
    # 3,000 simulated fair Take 5 draws: neither hot nor cold should beat k*k/n by much.
    expr = ("(() => { const r = P.seeded(11); const d = Array.from({length: 3000}, () => ({numbers: P.sample(39, 5, r)}));"
            f" return [P.walkForward(d, {json.dumps(TAKE5)}, 50, true, r), P.walkForward(d, {json.dumps(TAKE5)}, 50, false, r)]; }})()")
    for res in run(expr):
        assert res["draws"] == 2950 and res["expected"] == pytest.approx(25 / 39)
        assert abs(res["perDraw"] - res["expected"]) < 4 * res["se"]
    # Standard error is the hypergeometric one: var = k(K/N)((N-K)/N)((N-k)/(N-1)) with k = K.
    n, k = 39, 5
    var = k * (k / n) * ((n - k) / n) * ((n - k) / (n - 1))
    assert run(expr)[0]["se"] == pytest.approx((var / 2950) ** 0.5)


def test_from_rows_filters_era_and_orders_midday_first():
    rows = [["2026-01-02", "evening", [1, 2, 3, 4, 5], None, None, None],
            ["2026-01-02", "midday", [6, 7, 8, 9, 10], None, None, None],
            ["1999-01-01", None, [1, 2, 3, 4, 5], None, None, None]]
    d = run(f"P.fromRows({json.dumps(rows)}, '2000-01-01')")
    assert [x["time"] for x in d] == ["midday", "evening"]


def test_top_prize_odds_are_the_same_for_every_ticket():
    # The page's core claim: every ticket's top-prize odds equal the number of possible tickets.
    for game, pool, drawn, sp in [("powerball", 69, 5, 26), ("take5", 39, 5, 1)]:
        assert tiers(game)[0]["one_in"] == pytest.approx(comb(pool, drawn) * sp)


def test_generator_covers_current_games_without_retired_cash4life():
    all_games = json.loads((ROOT / "docs" / "data" / "games.json").read_text())
    expected = {g for g, config in all_games.items() if isinstance(config, dict) and not config["retired"]}
    covered = run("P.GAMES.concat(P.SIMPLE_GAMES)")
    assert len(covered) == len(expected)
    assert set(covered) == expected


def test_ordered_digit_picks_keep_repeats_and_leading_zeroes():
    for g, k in [("ny_numbers", 3), ("win4", 4)]:
        assert run(f"P.simplePick('{g}', {{white_pool:10, white_drawn:{k}}}, null, () => 0)") == {
            "digits": "0" * k, "oneIn": 10**k,
        }


def test_keno_full_match_odds_and_spot_counts():
    qd = run("""Array.from({length: 10}, (_, i) => P.simplePick('quick_draw',
        {white_pool: 80, white_drawn: 20}, i+1, P.seeded(i+1)))""")
    for k, pick in enumerate(qd, 1):
        assert len(pick["numbers"]) == len(set(pick["numbers"])) == k
        assert all(1 <= n <= 80 for n in pick["numbers"])
        assert pick["oneIn"] == pytest.approx(comb(80, k) / comb(20, k))
    p10 = run("P.simplePick('pick10', {white_pool:80, white_drawn:20}, null, P.seeded(2))")
    assert len(p10["numbers"]) == 10 and p10["oneIn"] == qd[-1]["oneIn"]
    assert run("""[0, 11, 2.5, null].every(s => {
        try { P.simplePick('quick_draw', {white_pool:80, white_drawn:20}, s, P.seeded(2)); return false; }
        catch { return true; }
    })""")


def test_wallet_zero_budget_and_free_plays_never_become_cash():
    t = tiers("take5")
    ticket = {"numbers": [1, 2, 3, 4, 5], "special": None}
    draws = [{"date": d, "numbers": [1, 2, 20, 21, 22], "special": None}
             for d in ["2026-01-01", "2026-01-02"]]
    base = f"{json.dumps(ticket)}, {json.dumps(draws)}, {json.dumps(TAKE5)}, {json.dumps(t)}"
    result = run(f"P.replay({base}, {{price: 1, budget: 1}})")
    assert result["freePlays"] == 1 and result["wins"] == {"2": 1}
    assert result["won"] == 0 and result["balance"] == 0 and result["brokeOn"] == "2026-01-02"
    zero = run(f"P.replay({base}, {{price: 1, budget: 0}})")
    assert zero["plays"] == 0 and zero["balance"] == 0 and zero["brokeOn"] == "2026-01-01"


def test_wallet_stops_at_unknown_jackpot_without_inventing_cash():
    t = tiers("powerball")
    pick = {"numbers": [1, 2, 3, 4, 5], "special": 7}
    draws = [pick | {"date": "2026-05-01"}, pick | {"date": "2026-05-04"}]
    r = run(f"P.replay({json.dumps(pick)}, {json.dumps(draws)}, {json.dumps(PB)}, {json.dumps(t)}, {{price: 2, budget: 50}})")
    assert r["jackpotOn"] == "2026-05-01"
    assert r["jackpots"] == r["plays"] == 1 and r["won"] == 0 and r["balance"] == 48
