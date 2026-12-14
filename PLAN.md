# Lottery Economics — v1 build plan

Goal: an educational static site plus a Python pipeline that shows, with exact
math and real draw data, what US lottery games actually pay, and that "hot
numbers" are noise. ~~No feature may suggest or predict numbers to play.~~ Replaced on 2026-12-14
(see "v4 plan" at the end): the site may suggest numbers, but never claims a pick improves the odds.

## Constraints discovered before building (2026-10-30)

The build container's network policy blocks `data.ny.gov`, `powerball.com`,
`megamillions.com`, `nylottery.ny.gov`, `irs.gov`, `tax.ny.gov`, and the JS CDNs.
PyPI and the npm registry are reachable. Web *search* works (snippets only).

Consequences:

1. Game rules and tax rates are verified through search snippets restricted to
   official domains. Every fact in `lottery/rules.py` / `config.py` carries the source URL
   and a `verified` flag saying exactly how it was checked.
2. Real draw data cannot be downloaded in this session. `ingest.py` is built and
   tested against a small Socrata-shaped test fixture, and the site renders
   an explicit "data not ingested yet" state. **No fabricated draw data is committed.**
   One command (`python -m lottery.build --ingest`) fills everything in once
   `data.ny.gov` is reachable (or from manually downloaded CSVs via `--from-dir`).
3. The site is tested locally with D3/TopoJSON installed from npm and served
   in place of the CDN URLs; the shipped site uses the CDN.

## Layout

```
lottery-economics/
  PLAN.md  README.md  requirements.txt
  lottery/
    config.py     # tax rates, cash ratio, split-model defaults (with sources)
    rules.py      # game matrices + prize tables with effective date ranges
    math.py       # exact odds, EV, Poisson jackpot-split model
    ingest.py     # Socrata pull -> tidy CSVs in data/, era tagging + validation
    stats.py      # frequencies, chi-square (with without-replacement correction),
                  # Bonferroni, fair-draw simulation
    build.py      # writes docs/data/*.json (the only thing the site reads)
  tests/          # pytest: odds vs official, EV identities, ingest, stats
  notebooks/analysis.ipynb
  docs/           # GitHub Pages root: index.html, css/, js/, data/
  scripts/check_links.py  # verifies state lottery URLs when network allows
```

## Steps (commit after each)

1. **Scaffold + plan** — this file, requirements, package skeleton.
2. **Rules + math engine** — eras for Powerball (3) and Mega Millions (5) and
   NY Numbers; exact odds per tier via hypergeometric counting; EV per $1
   (fixed tiers, jackpot at cash value, after federal+NYS+NYC tax);
   Poisson split model `E[share] = (1 - e^-λ)/λ`. Tests compare every tier
   with officially published odds.
3. **Ingest** — dataset IDs `d6yy-54nr` (Powerball), `5xaw-6ayf` (Mega Millions),
   `hsys-3def` (Numbers/Win-4). Paged SODA requests, header normalisation,
   era tagging by draw date, range validation per era (catches wrong era
   boundaries), idempotent re-runs. Tested on fixtures.
4. **Stats** — per game/era/ball-type frequency; Pearson chi-square with the
   exact (m-1)/(m-k) correction for drawing k of m without replacement,
   cross-checked by Monte Carlo; Bonferroni across all tests; simulation
   of fair histories showing hot/cold spread and zero half-to-half
   persistence. Notebook mirrors this.
5. **Build JSON** — `docs/data/games.json`, `ev.json`, `stats.json`,
   `simulation.json`, `states.json`.
6. **Website** — landing numbers, D3 US map, NY deep-dive panel (games, odds,
   EV, frequency charts, chi-square, simulation), other states panel
   (Powerball/Mega Millions participation + official link, "Deep dive coming
   soon"), EV calculator (JS port of the Python EV, checked against Python
   output in a test). Accessible: keyboard-focusable states, ARIA, list
   fallback for the map, prefers-color-scheme.
7. **Verify + document** — pytest green, Playwright screenshots of every panel
   at desktop and phone width, README (findings, commands, sources,
   assumptions, "How it works, explained").

## Out of scope (v1)

Other states' historical data, school-funding audit, scratch-off EV, AI features,
Power Play / Double Play / Just the Jackpot add-ons (base play only; noted).

---

# v2 plan (2026-10-31): all major NY games, history, number checker, sales

Still offline: data.ny.gov, the lottery sites and GitHub are unreachable. Rules are
checked through official-domain search snippets only; everything else is marked
`unverified` in code and on the site. No real or synthetic draws are committed.

## Research results that change scope

- **Cash4Life ended nationally on 2026-02-21** and NY replaced it with
  **Millionaire for Life** (first draw 2026-02-22, $5, 5/58 + 1/5). Both are added:
  Cash4Life as a retired game (its dataset `kwxv-fwze` is static), Millionaire for
  Life as current (dataset ID unknown: TODO).
- NY Lotto: 6/59 + bonus, $1 buys two plays, 40% of sales to prizes split
  75 / 7.25 / 5.5 / 6.25 / 6 % across tiers (pari-mutuel). A 2026 "odds correction"
  proposal quotes 3rd-prize odds 1 in 144,418.98; exact counting gives
  1 in 144,414.98 (matches the 2020 sheet). Reported, not resolved.
- Take 5: 5/39, $1, 50% of sales to prizes, jackpot 20% of that; match-2 wins a
  free Quick Pick. Lower-tier shares not found (unverified).
- Pick 10 fully verified (20 of 80 drawn, pick 10, $1, $5M top-prize liability cap).
- Quick Draw: 8-spot table verified; other spot tables partly verified (snippets
  from a 2020 PDF and a test subdomain) — unverified amounts flagged.
- Win 4 payouts: no official snippet found — unverified.
- Powerball / Mega Millions share of sales funding the jackpot: not found. Sales
  method (a) is disabled for them (no guessed constant); NY Lotto (30% of sales)
  and Take 5 (10% of sales) have verified shares.

## Steps (commit after each)

0. **Tax fix** — tax *all* prizes in EV ("owed" view, default). Keep a labelled
   "withholding only" view: federal 24% + NYS/NYC top rates on prizes over $5,000
   (IRS W-2G instructions; NYS Pub 140W). JS calculator gets the toggle.
1. **All NY games** — generalise rules (`kind`: lotto / digits / keno, bonus ball,
   pari-mutuel tiers, life prizes valued at cash option, per-value `verified`
   flags). Exact odds for every tier, EV per $1 (pre-tax, owed, withholding),
   tests against every published odds figure found.
2. **Parsers** — dataset registry (IDs or TODO); parsers for NY Lotto, Take 5,
   Win 4, Pick 10, Quick Draw, Cash4Life, Millionaire for Life; realistic sample-row
   tests. Export per-game, per-year JSON (`docs/data/draws/<game>/<year>.json`,
   Quick Draw per month, recent years only + full-history summary counts),
   50 MB hard cap per file, coverage vs. launch date reported, never gap-filled.
3. **Stats** — chi-square per game/era/ball set for every game (keno: 20 of 80
   with the (m-1)/(m-k) correction), Bonferroni across all.
4. **Sales estimator** (`lottery/sales.py`) — (a) Δcash jackpot ÷ jackpot share of
   sales; (b) pooled Poisson MLE `N = ΣW / Σp` from tier winner counts, with CI;
   comparison with official sales (error %, MAPE); scope labels (national vs NY).
   Inputs are CSV templates in `data/sales/` to be filled once online.
5. **Build + site** — games/EV for all games, Draw history tab (per game, sortable,
   searchable, paginated, CSV download, lazy year loading), Number checker
   (validation, exact odds, history hits, popular-pattern warnings), Ticket sales
   chart, tax-view toggle. Chromium check at desktop + phone.
6. **Docs + delivery** — README (findings, explainer for sales + checker), notebook,
   regenerated bundle, list of steps for when network/GitHub work.

---

# v3 plan (2026-12-08): where the money comes from and where it goes

(Called "Lottery v2" in the owner's own project notes; named v3 here because
`v2` above is already shipped.)

The network now reaches data.ny.gov, data.cityofnewyork.us and www2.census.gov,
so **everything in v3 is built and tested against real data**, not fixtures only.

## Questions v3 answers (each one a site section)

1. **Who buys the tickets?** Lottery sales per adult, by census tract (NYC) and by
   school district (statewide), against poverty rate, median household income and
   median home value.
2. **Does lottery money reach schools, or replace money that would have gone anyway?**
   (school-funding audit) Lottery Aid to Education vs total state formula aid,
   2002–2025, statewide and per district.
3. **Where does a dollar sold in a given place end up?** Payout split per $1
   (prizes, education, retailer commission, administration), then: sales collected
   inside each school district vs lottery aid paid back to that district.
4. **Are lottery retailers clustered like liquor stores?** Retailer and liquor-store
   density per tract vs poverty, and how many lottery retailers also hold a
   beer/wine license.
5. **"You won. Now what?"** An original role-play: pick a game and jackpot, choose
   lump sum or annuity, see taxes, then make a run of spending/saving/family
   decisions and watch the money over 30 years. Every number comes from the same
   tax and cash-value config as the EV calculator. No number picking.

## Data (all IDs checked against the live catalog on 2026-12-08)

| What | Source | ID |
|---|---|---|
| Daily sales per retailer by game, 2024– | data.ny.gov | `xyvi-fbb9` (aggregated server-side to a trailing 12 months per retailer) |
| Lottery retailers with coordinates | data.ny.gov | `2vvn-pdyi` |
| Lottery Aid to Education by district, 2002– | data.ny.gov | `9ypc-vjiq` |
| State school aid by district and category, 1996– | data.ny.gov | `9pb8-dg53` ("Total Formula-Based Aids") |
| Active liquor licenses | data.ny.gov | `9s3h-dpkz` (classes 0100 liquor store, 0091 wine store; 0081/0071/0082 grocery/drug beer) |
| Census tracts, NY school districts | Census TIGER/Line 2023 | `tl_2023_36_tract`, `tl_2023_36_unsd` (+ elsd/scsd) |
| NYC community school districts | data.cityofnewyork.us | `8ugf-3d8u` |
| Population, adults, poverty, income, home value | ACS 2019–2023 5-year, table-based summary file | B01003, B09021/B01001, B17001, B19013, B25077 |
| Payout split per $1 | NY Lottery annual reports (gaming.ny.gov) | URLs in `lottery/money.py` |

"Real estate prices" uses ACS median value of owner-occupied homes (B25077): a
survey estimate, not sales prices. Labelled as such.

## Steps (commit after each)

1. `lottery/geo.py` + `lottery/acs.py`: download TIGER + ACS once, cache processed
   output in `data/geo/` (small CSV + simplified GeoJSON). Point-in-polygon with
   shapely STRtree. Tests on tiny hand-made polygons plus real-data sanity checks
   (every NYC retailer lands in an NYC tract).
2. `lottery/retail.py`: trailing-12-month sales per retailer (SoQL `GROUP BY`),
   retailer list, liquor licenses, lottery aid, state aid. Validation as in
   `ingest.py`. Tests.
3. `lottery/money.py`: tract/district aggregates, spend per adult, weighted
   correlations, aid-share regularity test (is lottery aid a constant slice of
   formula aid per district?), year-over-year offset test, sales-vs-aid flow per
   district, retailer/liquor density. Tests.
4. Build JSON + site: "Where the money goes" panel inside the NY deep dive (NYC
   tract map with overlay switcher and click-to-inspect, statewide district
   scatter, audit charts, payout split), and the role-play page section.
   Desktop + phone check.
5. Weekly Action runs the money step; README findings + explainers.

## Out of scope (v3)

Other states, scratch-off EV, causal claims (all v3 results are correlations and
accounting identities, labelled so), individual-level data of any kind.

## v3 status (2026-12-08)

Steps 1–5 done on branch `claude/magical-thompson-x6ga1e`: pipeline (`retail.py`, `geo.py`,
`acs.py`, `money.py`), site section and role-play, README, 159 tests. Built and checked against
the real datasets. Found while building, and handled: lottery couriers (online sales booked at one
address) are excluded from local figures; NYC (43% of adults) is reported apart from the district
fifths; the 2025 aid file renamed districts and moved NYC to county "New York".

Not done / needs the owner: a static host (none is connected), and merging the branch to `main`.

---

# v4 plan (2026-12-14): number generator, virtual wallet, true vs. past-draw odds

## Decision log

- **2026-12-14 — rule change (owner's decision).** The v1 rule "no feature may suggest or
  predict numbers to play" is removed. The site may now suggest numbers. What stays: the site
  never *predicts* draws and never says, or implies, that any pick improves the chance of
  winning, because none does. Every combination has the same odds. Where it helps, the page
  shows this on the real draws instead of just stating it.

## Scope

A "Number generator" tab in the New York deep dive, for the five pick-numbers games with a
current rules era: Powerball, Mega Millions, NY Lotto, Take 5, Millionaire for Life.
(Numbers, Win 4, Pick 10 and Quick Draw play differently; they can follow later.)

1. **Suggested picks.** Four methods, plus "my own numbers":
   - random (like a Quick Pick);
   - random, avoiding popular patterns. Same odds; fewer people split a shared prize;
   - hot: numbers drawn most before the replay period starts;
   - cold: numbers drawn least.
   Hot and cold only count draws *before* the replay starts, so the replay never peeks at the
   future.
2. **Virtual wallet.** Play the pick in every real NY draw of the chosen period (6 months,
   12 months, 5 years, or the whole rules era), with a starting budget or no limit. It reports:
   - spent, won back, back per $1, and when the wallet ran out;
   - every win by tier, next to how many wins the odds predict.
   Pari-mutuel prizes use typical amounts, marked ≈. A jackpot hit is counted but not given
   a dollar value, because jackpot amounts aren't in the data. Mega Millions' built-in
   multiplier isn't in the draw data, so its average (3×) is used.
3. **True odds vs. "odds" from past draws.** For each picked number: how often it turned up
   before the period, written as odds, next to the true per-draw chance.
4. **Hot/cold test on the real draws.** A walk-forward test: before each draw, take the
   hot/cold numbers of the previous 50 draws, count matches in the next one, and compare
   with chance (k²/n). A ±2 standard-error band is used, from the hypergeometric variance.

Engine: `docs/js/picks.js`, pure functions tested from Python (`tests/test_picks_js.py`).
Page: `docs/js/picker.js`.

## Out of scope (v4)

Claims that any method raises the odds; "due number" or pattern predictions; add-ons
(Power Play); real-money anything. The wallet is virtual and educational.

