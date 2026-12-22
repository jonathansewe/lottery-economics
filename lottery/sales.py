"""Estimate tickets sold per draw for jackpot games, two independent ways.

(a) Jackpot growth.  When nobody hits the jackpot, the next draw's *cash* jackpot
    grows by (share of sales funding the jackpot) x (sales). So
        sales ~= (cash_next - cash_now) / share,   tickets = sales / price.
    Needs the share from official game rules. Verified for NY Lotto (40% of sales
    to prizes x 75% to the jackpot = 30%) and Take 5 (50% x 20% = 10%). Not found
    for Powerball / Mega Millions, so method (a) is disabled for them rather than
    run on a guessed constant.
    Caveats: advertised jackpots are forecasts from projected sales; interest and
    rounding move the cash value too.

(b) Winner counts.  Each ticket wins tier i with known probability p_i, so the
    number of winners W_i ~ Poisson(N p_i). The maximum-likelihood estimate of N
    from several tiers at once is
        N_hat = sum(W_i) / sum(p_i)
    with standard error sqrt(sum W_i) / sum(p_i) (Poisson variance = mean).
    Big low tiers (tens of thousands of winners) make this precise.
    Caveat: players don't pick uniformly at random, so a draw of "popular"
    numbers may have more winners than average. The interval describes counting
    noise under the model only; it does not cover model error or unexplained
    differences in geographic scope, cutoff, or add-on treatment.

Scope: Powerball and Mega Millions winner counts and jackpots are national, so
those estimates are national ticket sales, not New York's. NY Lotto and Take 5
are New York-only games.

Inputs (fill these in once the official sites are reachable; see data/sales/README.md):
  data/sales/jackpots.csv        game,draw_date,jackpot_cash,jackpot_won,source_url
  data/sales/winners.csv         game,draw_date,scope,tier,winners,source_url
  data/sales/official_sales.csv  game,period_start,period_end,scope,sales_dollars,source_url,expected_draws,base_play_only
"""

from __future__ import annotations

import math
from datetime import date
from pathlib import Path

import pandas as pd

from . import rules
from . import math as lm

ROOT = Path(__file__).resolve().parent.parent
SALES_DIR = ROOT / "data" / "sales"

# share of each $ of sales that funds the jackpot: (value or None, verified, source)
JACKPOT_SHARE_OF_SALES = {
    "ny_lotto": (0.40 * 0.75, True, "https://test.nylottery.ny.gov/lotto (40% to prizes; jackpot 75% of that)"),
    "take5": (0.50 * 0.20, True, "https://nylottery.ny.gov/draw-game/?game=take5 (50% to prizes; jackpot 20%)"),
    "powerball": (None, False, "not found in official sources (2026-10-31); method (a) disabled"),
    "mega_millions": (None, False, "not found in official sources (2026-10-31); method (a) disabled"),
}
GAME_SCOPE = {"powerball": "national", "mega_millions": "national", "ny_lotto": "NY", "take5": "NY",
              "millionaire_for_life": "national", "cash4life": "national"}

TEMPLATES = {
    "jackpots.csv": "game,draw_date,jackpot_cash,jackpot_won,source_url\n",
    "winners.csv": "game,draw_date,scope,tier,winners,source_url\n",
    "official_sales.csv": "game,period_start,period_end,scope,sales_dollars,source_url,expected_draws,base_play_only\n",
}


def tier_key(white: int, special) -> str:
    """'3+1', '5+0', or '4' when the special ball doesn't matter."""
    return str(white) if special is None else f"{white}+{special}"


def tier_probabilities(game: str, era=None) -> dict[str, float]:
    era = era or rules.current_era(game)
    return {tier_key(t.white, t.special): float(lm.tier_probability(era, t.white, t.special))
            for t in era.tiers}


# ---------------------------------------------------------------------------
# (a) jackpot growth
# ---------------------------------------------------------------------------
def from_jackpot_growth(game: str, jackpots: pd.DataFrame) -> pd.DataFrame:
    """One estimate per draw that followed a draw with no jackpot winner."""
    share = JACKPOT_SHARE_OF_SALES.get(game, (None,))[0]
    cols = ["game", "draw_date", "method", "scope", "tickets", "ci_low", "ci_high"]
    if share is None:
        return pd.DataFrame(columns=cols)
    price = rules.current_era(game).price
    j = jackpots[jackpots["game"] == game].sort_values("draw_date").reset_index(drop=True)
    out = []
    for prev, cur in zip(j.itertuples(), j.iloc[1:].itertuples()):
        if _truthy(prev.jackpot_won):
            continue  # jackpot reset: growth says nothing about sales
        sales = (cur.jackpot_cash - prev.jackpot_cash) / share
        if sales <= 0:
            continue
        out.append({"game": game, "draw_date": cur.draw_date, "method": "jackpot_growth",
                    "scope": GAME_SCOPE.get(game, "NY"), "tickets": sales / price,
                    "ci_low": None, "ci_high": None})
    return pd.DataFrame(out, columns=cols)


def _truthy(v) -> bool:
    return str(v).strip().lower() in ("1", "true", "yes", "y")


# ---------------------------------------------------------------------------
# (b) winner counts
# ---------------------------------------------------------------------------
def pooled_estimate(winners: dict[str, int], probs: dict[str, float]) -> tuple[float, float, float]:
    """MLE of tickets N from Poisson winner counts W_i ~ Poisson(N p_i), with 95% CI."""
    w = sum(winners.values())
    p = sum(probs[k] for k in winners)
    n_hat = w / p
    se = math.sqrt(w) / p
    return n_hat, max(0.0, n_hat - 1.96 * se), n_hat + 1.96 * se


def from_winner_counts(game: str, winners: pd.DataFrame) -> pd.DataFrame:
    """One estimate per (draw, scope). Tiers not in the game's table raise."""
    cols = ["game", "draw_date", "method", "scope", "tickets", "ci_low", "ci_high"]
    w = winners[winners["game"] == game]
    out = []
    for (d, scope), part in w.groupby(["draw_date", "scope"]):
        try:
            era = rules.era_for(game, date.fromisoformat(d))
        except ValueError:
            era = None
        if era is None or not era.tiers:
            continue
        probs = tier_probabilities(game, era)
        if part["tier"].astype(str).duplicated().any() or any(
            not math.isfinite(n) or n < 0 or int(n) != n for n in part["winners"]
        ):
            raise ValueError(f"{game}: duplicate tier or invalid winner count on {d}")
        counts = {str(r.tier): int(r.winners) for r in part.itertuples()}
        unknown = set(counts) - set(probs)
        if unknown:
            raise ValueError(f"{game}: unknown tiers {unknown}; expected {sorted(probs)}")
        if sum(counts.values()) == 0:
            continue
        n, lo, hi = pooled_estimate(counts, probs)
        out.append({"game": game, "draw_date": d, "method": "winner_counts", "scope": scope,
                    "tickets": n, "ci_low": lo, "ci_high": hi,
                    "source_url": part["source_url"].iloc[0] if "source_url" in part and part["source_url"].nunique() == 1 else None})
    return pd.DataFrame(out, columns=cols + ["source_url"])


# ---------------------------------------------------------------------------
# comparison with official figures
# ---------------------------------------------------------------------------
def compare_with_official(estimates: pd.DataFrame, official: pd.DataFrame) -> pd.DataFrame:
    """Compare only equal scope and full periods with independent draw coverage,
    a single known base price, and a benchmark explicitly excluding add-ons."""
    rows = []
    for o in official.itertuples():
        if not _truthy(getattr(o, "base_play_only", None)) or not math.isfinite(o.sales_dollars) or o.sales_dollars <= 0:
            continue
        era = rules.era_for(o.game, date.fromisoformat(o.period_start))
        if era is None or not era.contains(date.fromisoformat(o.period_end)):
            continue
        expected = getattr(o, "expected_draws", None)
        if expected is None or not math.isfinite(expected) or expected < 1 or int(expected) != expected:
            continue
        official_tickets = o.sales_dollars / era.price
        mask = ((estimates["game"] == o.game) & (estimates["scope"] == o.scope)
                & (estimates["draw_date"] >= o.period_start) & (estimates["draw_date"] <= o.period_end))
        for method, part in estimates[mask].groupby("method"):
            if len(part) != expected or part["draw_date"].nunique() != expected:
                continue
            est = part["tickets"].sum()
            rows.append({"game": o.game, "scope": o.scope, "method": method,
                         "period_start": o.period_start, "period_end": o.period_end,
                         "draws_estimated": int(len(part)), "official_tickets": official_tickets,
                         "estimated_tickets": est,
                         "error_pct": 100 * (est - official_tickets) / official_tickets})
    return pd.DataFrame(rows)


def mape(comparison: pd.DataFrame) -> dict:
    """Mean absolute percentage error per (game, method)."""
    if comparison.empty:
        return {}
    g = comparison.assign(abs_err=comparison["error_pct"].abs()).groupby(["game", "method"])["abs_err"].mean()
    return {f"{game}/{method}": float(v) for (game, method), v in g.items()}


# ---------------------------------------------------------------------------
# I/O
# ---------------------------------------------------------------------------
def ensure_templates(sales_dir: Path = SALES_DIR) -> None:
    sales_dir.mkdir(parents=True, exist_ok=True)
    for name, header in TEMPLATES.items():
        if not (sales_dir / name).exists():
            (sales_dir / name).write_text(header)


def _read(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path) if path.exists() else pd.DataFrame()
    for c in ("draw_date", "period_start", "period_end"):
        if c in df.columns:
            df[c] = pd.to_datetime(df[c]).dt.date.astype(str)
    return df


def report(sales_dir: Path = SALES_DIR, ny_daily: Path | None = None) -> dict:
    """Everything the site's sales chart needs. Empty inputs -> available False."""
    jackpots = _read(sales_dir / "jackpots.csv")
    winners = _read(sales_dir / "winners.csv")
    official = _read(sales_dir / "official_sales.csv")
    parts = []
    for game in JACKPOT_SHARE_OF_SALES:
        if not jackpots.empty:
            parts.append(from_jackpot_growth(game, jackpots))
        if not winners.empty and game in set(winners["game"]):
            parts.append(from_winner_counts(game, winners))
    parts = [p for p in parts if not p.empty]
    est = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(
        columns=["game", "draw_date", "method", "scope", "tickets", "ci_low", "ci_high"])
    comp = compare_with_official(est, official) if not official.empty and not est.empty else pd.DataFrame()
    return {
        "available": not est.empty,
        "shares": {g: {"share": v[0], "verified": v[1], "source": v[2]} for g, v in JACKPOT_SHARE_OF_SALES.items()},
        "scope": GAME_SCOPE,
        "estimates": est.astype(object).where(est.notna(), None).to_dict("records"),
        "comparisons": comp.to_dict("records") if not comp.empty else [],
        "mape": mape(comp),
        "official_available": not official.empty,
        "ny": ny_actual(ny_daily if ny_daily is not None else NY_SALES_DAILY),
    }


# ---------------------------------------------------------------------------
# New York's actual sales (data.ny.gov xyvi-fbb9, summed over every retailer per day).
# Built by retail.ingest() into data/money/ny_sales_daily.csv. These are real figures, not
# estimates, but they are New York's sales only (Powerball and Mega Millions are sold in
# other states too).

NY_SALES_DAILY = ROOT / "data" / "money" / "ny_sales_daily.csv"
NY_SALES_SOURCE = {"dataset": "xyvi-fbb9", "title": "Lottery Daily Retailer Sales (By Game): Beginning 2024",
                   "url": "https://data.ny.gov/d/xyvi-fbb9"}

# game -> (base columns = plays, extra columns = products sold with the game, plays countable?)
# Column meanings are the dataset's own descriptions (e.g. "Daily POWERPLAY Sales",
# "Daily NUMBERS INSTANT WIN Sales", "Daily JUST THE JACKPOT Sales").
NY_SALES_GAMES = {
    "powerball": (["powerball"], ["powerplay", "doubleplay"], True),
    "mega_millions": (["mega"], ["megaplier", "jtj", "game0_mm_iw"], True),
    "millionaire_for_life": (["m4l"], [], True),
    "cash4life": (["c4l"], [], True),
    "ny_lotto": (["lotto"], [], True),
    "take5": (["t5_day", "t5_eve"], ["take5_iw"], True),
    "pick10": (["pick10"], [], True),
    "quick_draw": (["quick_draw"], ["qd_extra"], False),
    "ny_numbers": (["numbers_day", "numbers_eve"], ["numbers_iw"], False),
    "win4": (["win4_day", "win4_eve"], ["win4_iw"], False),
}
WHY_NO_PLAYS = "the player chooses how much to bet on each play, so dollars can't be turned into a number of plays"


def play_prices(game: str, days: pd.Series, draws_csv: Path | None = None) -> pd.Series:
    """Price of one play for tickets sold on each day.

    A ticket is for the *next* draw, so a sale is priced by the era of the next draw on or after
    that day (Mega Millions' $5 tickets went on sale right after the last $2 draw, 2025-04-04).
    Falls back to the era containing the sale date when no draw history is available."""
    eras = sorted((e for e in rules.ERAS.values() if e.game == game), key=lambda e: e.first_draw)
    if not eras:
        return pd.Series([None] * len(days), index=days.index, dtype=object)
    day = pd.to_datetime(days)
    ref = day
    draws_csv = draws_csv if draws_csv is not None else ROOT / "data" / f"{game}.csv"
    if draws_csv.exists():
        dd = pd.to_datetime(pd.read_csv(draws_csv, usecols=["draw_date"])["draw_date"]).sort_values().unique()
        idx = dd.searchsorted(day.values, side="left")
        nxt = pd.Series([dd[i] if i < len(dd) else pd.NaT for i in idx], index=day.index)
        ref = nxt.fillna(day)

    def price(d):
        d = d.date()
        for e in reversed(eras):
            if e.first_draw <= d:
                return e.price
        return eras[0].price
    return ref.map(price)


def ny_actual(path: Path = NY_SALES_DAILY) -> dict:
    """Monthly New York sales by game, last-12-month totals, and plays where a play has one price."""
    if not path.exists():
        return {"available": False, "source": NY_SALES_SOURCE}
    d = pd.read_csv(path)
    d["month"] = d["bus_day"].str.slice(0, 7)
    last_day = d["bus_day"].max()
    months = sorted(d["month"].unique())
    partial = months[-1] if pd.Timestamp(last_day) != pd.Timestamp(last_day) + pd.offsets.MonthEnd(0) else None
    complete = [m for m in months if m != partial]
    out_games, monthly = {}, {}
    for g, (base, extra, countable) in NY_SALES_GAMES.items():
        b = d[[c for c in base if c in d]].sum(axis=1)
        x = d[[c for c in extra if c in d]].sum(axis=1) if extra else pd.Series(0.0, index=d.index)
        plays = (b / play_prices(g, d["bus_day"]).astype(float)) if countable else None
        frame = pd.DataFrame({"month": d["month"], "base": b, "extra": x})
        if plays is not None:
            frame["plays"] = plays
        m = frame.groupby("month").sum().reindex(months).fillna(0.0)
        monthly[g] = {"sales": m["base"].round(0).tolist(), "extra": m["extra"].round(0).tolist(),
                      "plays": m["plays"].round(0).tolist() if plays is not None else None}
        out_games[g] = {"label": rules.GAME_LABELS[g], "base_columns": base, "extra_columns": extra,
                        "plays_counted": countable, "why_no_plays": None if countable else WHY_NO_PLAYS}
    # Last 12 complete months.
    last12 = complete[-12:]
    rows = []
    for g in NY_SALES_GAMES:
        idx = [months.index(m) for m in last12]
        s = sum(monthly[g]["sales"][i] for i in idx)
        x = sum(monthly[g]["extra"][i] for i in idx)
        p = sum(monthly[g]["plays"][i] for i in idx) if monthly[g]["plays"] is not None else None
        rows.append({"game": g, "sales": s, "extra": x, "total": s + x, "plays": p})
    grand = sum(r["total"] for r in rows)
    for r in rows:
        r["share"] = r["total"] / grand if grand else None
    rows.sort(key=lambda r: -r["total"])
    return {"available": True, "source": NY_SALES_SOURCE, "first_day": d["bus_day"].min(), "last_day": last_day,
            "months": months, "partial_month": partial, "games": out_games, "monthly": monthly,
            "last12": {"from": last12[0], "to": last12[-1], "total": grand, "rows": rows},
            "facts": ny_facts(months, complete, monthly)}


def ny_facts(months: list[str], complete: list[str], monthly: dict) -> dict:
    """Numbers the page's sentences quote, computed here so the text never drifts from the data."""
    def series(g, k):
        return {m: v for m, v in zip(months, monthly[g][k]) if m in complete}
    pb = series("powerball", "sales")
    pb_med = float(pd.Series(list(pb.values())).median())
    pb_top = max(pb, key=pb.get)
    mm_p, mm_s = series("mega_millions", "plays"), series("mega_millions", "sales")
    before = [m for m in complete if "2024-04" <= m <= "2025-03"]     # 12 months at $2
    after = [m for m in complete if "2025-05" <= m <= "2026-04"]      # 12 months at $5 (April 2025 mixed)
    mm = None
    if len(before) == 12 and len(after) == 12:
        mm = {"before": [before[0], before[-1]], "after": [after[0], after[-1]],
              "plays_before": sum(mm_p[m] for m in before) / 12, "plays_after": sum(mm_p[m] for m in after) / 12,
              "sales_before": sum(mm_s[m] for m in before) / 12, "sales_after": sum(mm_s[m] for m in after) / 12}
    return {"powerball_top_month": pb_top, "powerball_top_sales": pb[pb_top], "powerball_median_month": pb_med,
            "mega_millions_price_change": mm}
