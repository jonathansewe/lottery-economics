# Lottery Economics

An educational static website plus a Python analysis pipeline that shows what US lottery games
really pay back. It covers every major New York Lottery draw game: Powerball, Mega Millions, NY Lotto,
Take 5, Numbers, Win 4, Pick 10, Quick Draw, Millionaire for Life and the retired Cash4Life. It uses exact combinatorial odds and real NY Open Data draw history. Its number
generator will suggest picks, but it never "predicts" a draw or claims a pick beats the odds. The whole point is that none can.

It also follows the money (v3): who buys the tickets, neighbourhood by neighbourhood; whether
lottery money actually adds to school funding or replaces money schools would get anyway; how
much comes back to each school district; and a "You won. Now what?" role-play.

- **Python** (`lottery/`) computes every number: odds, expected value, statistics, simulations.
- **The website** (`docs/`) is plain HTML/CSS/JS + D3. It only reads JSON files that Python
  precomputed, so it needs no backend and any static host can serve `docs/` as-is.
- **Live site:** <https://jonathansewe.github.io/lottery-economics/>, served by GitHub Pages from
  `main` / `docs/` (first deployed 2026-12-12). Every push to `main` redeploys it; see [Deploying](#deploying).

> **Status (2026-12-12).**
> 1. **Draw data comes from a GitHub Action.** `.github/workflows/ingest.yml` runs every Monday
>    (and on demand from the Actions tab): it runs the tests, then
>    `python -m lottery.build --ingest --qd-since 2024`, and commits `data/`, `docs/data/` and the
>    findings section of this README back to `main`. GitHub Pages redeploys from that commit.
>    It has run successfully every week since 2026-11-30. Nothing in this repo is made-up draw data.
> 2. The draw-game parsers (v1/v2) were written without network access and tested on fixtures;
>    the weekly Action has since run them on the real datasets. The v3 money pipeline was built
>    and checked against the real datasets directly (data.ny.gov, Census, NYC Open Data).
> 3. Game rules and tax rates were checked through search-engine snippets of the official
>    pages. Every value records how it was checked (see `lottery/rules.py`, `lottery/config.py`).

---

## Key findings

### From the math (exact, independent of draw data)

| Per $1 spent | Powerball ($2) | Mega Millions ($5) | NY Numbers ($1 straight) |
|---|---|---|---|
| Starting jackpot ($20M / $50M), as advertised | $0.19 | $0.26 | — |
| …at cash value, after tax owed on every prize (federal + NYS + NYC) | **$0.08** | **$0.11** | **$0.24** |
| …same, but only the tax *withheld* on prizes over $5,000 (not your final bill) | $0.14 | $0.21 | $0.50 |
| $1 billion jackpot, as advertised | $1.87 | $0.91 | — |
| …cash, after tax owed, with jackpot splitting (200M other tickets, assumed) | **$0.33** | **$0.21** | — |
| Break-even advertised jackpot, cash, before tax, no splitting | $1.17 billion | $2.62 billion | never |
| …after tax owed | $2.66 billion | $6.25 billion | never |

- **The "positive EV" billion-dollar jackpot is an illusion.** At $1B, Powerball's advertised
  number suggests $1.87 back per $1. Three corrections bring it to about $0.33: the cash option
  (42% of the advertised amount), 51.8% top-bracket tax for an NYC resident, and a roughly 50%
  chance someone else also wins (when 200M other tickets are sold).
- **Small prizes are a fixed rebate.** Powerball's non-jackpot tiers return $0.16 per $1 (about
  $0.08 after tax owed). Mega Millions' built-in multiplier averages exactly ×3, so its fixed tiers
  return $0.22 per $1. That's why Mega Millions beats Powerball at small jackpots despite the
  $5 price.
- **NY Numbers is the "best" of the three at 50 cents on the dollar before tax** (24 cents after
  tax owed), and it never changes, because every prize is fixed.
- All 30 published "1 in X" odds (27 prize tiers across Powerball and the Mega Millions 2017 and 2025 eras,
  plus 3 NY Numbers plays) match the exact combinatorial values. The tests check this.

### Every New York game, per $1

| Game | Play | Before tax | After tax owed | After withholding only |
|---|---|---|---|---|
| Powerball ($2) | $20M starting jackpot, cash, splitting | $0.17 | **$0.08** | $0.14 |
| Mega Millions ($5) | $50M starting jackpot, cash, splitting | $0.24 | **$0.11** | $0.21 |
| NY Lotto ($1 = 2 plays) | pari-mutuel, 40% of sales to prizes | $0.40 | **$0.19** | $0.27 |
| Take 5 ($1) | pari-mutuel, 50% of sales to prizes | $0.50 | **$0.24** | $0.46 |
| NY Numbers ($1) | straight / box | $0.50 / $0.48 | **$0.24** / $0.23 | $0.50 / $0.48 |
| Win 4 ($1) | straight / any box | $0.50 / $0.48 | **$0.24** / $0.23 | $0.50 / $0.48 (payouts unverified) |
| Pick 10 ($1) | 10 numbers | $0.50 | **$0.24** | $0.46 |
| Quick Draw ($1) | 2–10 spots / 1 spot | $0.59–0.60 / $0.50 | **$0.29** / $0.24 | $0.58–0.60 / $0.50 (some tiers unverified) |
| Millionaire for Life ($5) | top prizes at cash value | $0.53 | **$0.26** | $0.43 |
| Cash4Life ($2, retired) | top prizes at assumed value | $0.52 | **$0.25** | $0.44 (unverified values) |

The "before tax" column already shows the design: every game keeps between 40% and 60% of
what's bet, except Powerball and Mega Millions, which keep 76–83% unless the jackpot is huge.
Quick Draw, despite looking like the most "gambling-like" game, has the best payout ratio.

**Published figures that don't match exact counting** (each is pinned in a test):

- NY Lotto 3rd prize: a 2026 Gaming Commission "odds correction" proposal says 1 in 144,418.98.
  Exact counting gives 312 / C(59,6) = **1 in 144,414.98**, the same as the 2020 odds sheet.
- Pick 10 overall odds: published 1 in 17.00. Every tier matches, but the exact overall is
  **1 in 16.94**.
- Take 5 overall odds: NY's page says 1 in 8.7; exact is **1 in 8.77**.
- Millionaire for Life overall: powerball.com says 1 in 8.46, NY says 8.47; exact is
  **1 in 8.4677** (NY rounds, powerball.com truncates).

### From the draw data

<!-- findings:start -->
- **Fairness tests:** 34 chi-square tests (every game, rule era and ball set, never pooled). Bonferroni threshold: p < 0.05/34 = 0.0015. **None** fall below it: the draws are consistent with every ball being equally likely.
- Smallest raw p-value: 0.107 (Win 4 0000-9999, digit_3). With 34 tests, the smallest p is expected to be around 1/35 ≈ 0.03 by chance alone.
- **Powerball 5/69 + 1/26 ($2), 1445 draws:** the gap between the most and least drawn white ball is 48, at the 64th percentile of fair simulated histories. Half-to-half rank correlation of ball counts is 0.164 (fair 90% range -0.18 to 0.19): inside the range, so no sign that hot balls stay hot. The 10 most-drawn balls of the first half came up 53.6 times each in the second half, against 52.4 expected for any ball.
- **Mega Millions 5/70 + 1/24 ($5), 176 draws:** the gap between the most and least drawn white ball is 14, at the 21st percentile of fair simulated histories. Half-to-half rank correlation of ball counts is 0.204 (fair 90% range -0.18 to 0.20): above the range. Fair draws land above it 5% of the time. With 2 games checked, at least one lands outside by luck alone 19% of the time even if every game is fair. The chi-square tests above, which correct for testing many things at once, find nothing. The 10 most-drawn balls of the first half came up 7.2 times each in the second half, against 6.3 expected for any ball.
<!-- findings:end -->

The simulation already shows the main point without any real data. In 1,000 perfectly fair
Powerball draws, the most-drawn and least-drawn white balls differ by 31–48 draws in 90% of
fair histories. "Hot" and "cold" numbers are what fairness looks like. And the counts in the
first half of a history are uncorrelated with the second half (mean rank correlation ≈ 0.00),
so past frequency tells you nothing.

### Where the money goes (v3, from real data)

Computed by `python -m lottery.money` from the state's own datasets (sources below). Rewritten by
every build.

<!-- money:start -->
- **Where tickets are sold.** Retailer sales divided by estimated aggregate household income are **1.44%** in the highest-poverty fifth of eligible New York census tracts vs **0.47%** in the lowest-poverty fifth (NYC: 1.54% vs 0.38%). Per adult: $546 vs $418. Sales window 2025-12-01 to 2026-12-01; sales are counted where tickets are sold, not where buyers live. This is not household spending.
- **Retailers vs liquor stores.** 11.8 lottery retailers per 10,000 adults in the poorest fifth vs 8.9 in the richest; liquor stores 2.3 vs 2.0. 70% of lottery retailers are within 25 m of an off-premises alcohol licence.
- **School-funding audit.** Lottery aid rose from $1.84B (2002–03) to $3.72B (2025–26) while its share of formula aid fell from 13.2% to 10.0%. In 7 of the 9 years lottery aid fell, the rest of school aid rose anyway. Fitted offset: −$1.18 of other aid per $1 of lottery aid (95% interval -2.69 to 0.33). This is descriptive, not a causal effect.
- **Lottery aid is a slice of formula aid.** In 2025–26 it was 10.0% of formula aid statewide and between 8.2% and 11.1% for the middle half of matched districts.
- **Allocations versus modeled sales revenue.** Outside NYC, the highest-poverty fifth of analyzed districts show $2.41 of recorded lottery aid per $1 of modeled education revenue from local stores; the lowest-poverty fifth $1.29. These amounts cover different periods and do not trace local dollars. NYC is one unit for this state-aid comparison, not 32 community districts.
<!-- money:end -->

What the audit does and does not show: the Lottery's annual report says lottery revenue is
distributed "by the same statutory formula used to distribute other state aid to education", so
lottery money always *reaches* schools. The question is whether schools get *more in total*
because of it. Total formula aid did not dip in the years lottery aid fell, and lottery aid is a
near-constant slice of each district's formula aid. That is what substitution looks like. The
year-to-year regression alone is too noisy to prove it (its confidence interval includes 0),
so the site says "consistent with", not "proven". A 1998 State Comptroller report reached the
same conclusion (seen via search snippet only).

---

## How to run it

Requires Python 3.11+.

```bash
cd lottery-economics
python -m venv .venv && source .venv/bin/activate   # isolated environment (Windows: .venv\Scripts\activate)
pip install -r requirements.txt                     # pandas, numpy, scipy, requests, pytest (+ notebook tools)

python -m pytest                                    # odds vs official, EV, ingest, export, stats, sales, money, JS parity
python -m lottery.build --ingest                    # download draws from data.ny.gov -> data/*.csv,
                                                    # then write docs/data/*.json and refresh the README findings
python -m http.server 8000 -d docs                  # serve the site; open http://localhost:8000
```

What each command does:

| Command | What it does |
|---|---|
| `python -m lottery.ingest` | Pages through the three Socrata datasets and writes tidy, era-tagged `data/powerball.csv`, `data/mega_millions.csv`, `data/ny_numbers.csv` plus `data/manifest.json` (row counts, dates, warnings). Safe to re-run: it rebuilds from the full source every time. Set `SOCRATA_APP_TOKEN` to avoid anonymous rate limits. |
| `python -m lottery.ingest --games powerball take5` | Same, selected games only. Game keys: `powerball mega_millions ny_numbers win4 ny_lotto take5 pick10 quick_draw cash4life millionaire_for_life`. |
| `python -m lottery.ingest --games quick_draw --qd-since 2024` | Quick Draw has 100k+ draws a year; this downloads from 2024 on only. |
| `python -m lottery.ingest --from-dir ~/Downloads` | Use files you exported by hand from data.ny.gov ("Export" → CSV) named `powerball.csv`, `mega_millions.csv`, `ny_numbers.csv`. Useful behind a restrictive network. |
| `python -m lottery.build` | Recompute everything into `docs/data/*.json` from whatever is in `data/`, and rewrite the findings section above. |
| `python -m lottery.build --ingest` | Ingest draws **and** the v3 money data, then build. **This is the one command for updating the site.** |
| `python -m lottery.retail` | v3 only: download retailer sales (trailing 12 full months), lottery aid, state school aid and liquor licences into `data/money/`. |
| `python -m lottery.money` | v3 only: join them with Census tracts and school districts, write `docs/data/money/`. |
| `python -m lottery.build --ingest --qd-since 2024` | Same, Quick Draw from 2024 on only. This is what the weekly GitHub Action runs. |
| `python scripts/make_notebook.py` then `jupyter nbconvert --to notebook --execute --inplace notebooks/analysis.ipynb` | Regenerate and execute the notebook (run from `lottery-economics/`). |
| `python scripts/check_links.py` | Request every state-lottery URL and rule source. Run before publishing (these links were not verified at build time). |
| `python -m http.server 8000 -d docs` | The site uses `fetch()` for its JSON, which browsers block on `file://`, so serve it over HTTP. |

## Project layout

```
lottery/
  config.py   tax rates, cash-value ratios, ticket-sales scenarios: every assumption, with sources
  rules.py    game matrices + prize tables per era (effective dates, source URLs, how verified)
  math.py     exact odds, EV per $1, Poisson jackpot-split model, break-even jackpot
  ingest.py   Socrata download → tidy CSV, era tagging, validation
  stats.py    frequencies, chi-square (+ without-replacement correction), Bonferroni, simulations
  states.py   which jurisdictions sell Powerball / Mega Millions + lottery website links
  export.py   splits draws into docs/data/draws/<game>/<year>.json (Quick Draw: per month, recent years)
  sales.py    ticket-sales estimator (jackpot growth, winner counts) + comparison with official sales
  build.py    writes docs/data/*.json and the README findings section
  retail.py   v3: retailer sales, lottery aid, state school aid, liquor licences (data.ny.gov)
  geo.py      v3: Census TIGER tracts and school districts, point-in-polygon, GeoJSON for the site
  acs.py      v3: American Community Survey 5-year estimates (keyless table-based summary file)
  money.py    v3: who buys, school-funding audit, money flow per district, payout split
tests/        pytest suite
data/sales/   hand-filled inputs for the sales estimator (empty templates + README)
notebooks/analysis.ipynb
docs/         the website (GitHub Pages root): index.html, css/, js/{ev,charts,nygames,picks,picker,app}.js, data/*.json, data/draws/
scripts/      notebook generator, link checker
```

## Data sources

| What | Source | ID / URL |
|---|---|---|
| Powerball draws (2010–) | NY Open Data, *Lottery Powerball Winning Numbers: Beginning 2010* | `d6yy-54nr`, https://data.ny.gov/Government-Finance/Lottery-Powerball-Winning-Numbers-Beginning-2010/d6yy-54nr |
| Mega Millions draws (2002–) | NY Open Data, *Lottery Mega Millions Winning Numbers: Beginning 2002* | `5xaw-6ayf`, https://data.ny.gov/Government-Finance/Lottery-Mega-Millions-Winning-Numbers-Beginning-20/5xaw-6ayf |
| NY Numbers draws (1980–) | NY Open Data, *Lottery Daily Numbers/Win-4 Winning Numbers: Beginning 1980* | `hsys-3def`, https://data.ny.gov/d/hsys-3def |
| NY Lotto draws (2001–) | NY Open Data | `6nbc-h7bj` |
| Take 5 draws (1992–) | NY Open Data | `dg63-4siq` |
| Win 4 draws | NY Open Data (same dataset as Numbers) | `hsys-3def` |
| Pick 10 draws (1987–) | NY Open Data | `bycu-cw7c` |
| Quick Draw draws (2013–) | NY Open Data | `7sqk-ycpk` |
| Cash4Life draws (2014–2026, retired) | NY Open Data | `kwxv-fwze` |
| Millionaire for Life draws (2026–) | NY Open Data, *Lottery Millionaire For Life Winning Numbers: Beginning 2026* | `a4w9-a3tp`, https://data.ny.gov/d/a4w9-a3tp |
| NY game rules (Lotto, Take 5, Pick 10, Quick Draw, Cash4Life, Numbers) | nylottery.ny.gov odds & prizes sheets, gaming.ny.gov rules | URLs in `lottery/rules.py` |
| Millionaire for Life | powerball.com prize chart, gaming.ny.gov launch release | URLs in `lottery/rules.py` |
| Withholding rules | IRS W-2G instructions (24% over $5,000), NYS Pub 140W | URLs in `lottery/config.py` |
| Powerball rules, prizes, odds | powerball.com prize chart & media center; NY Lottery odds sheet | URLs in `lottery/rules.py` |
| Mega Millions rules, prizes, odds, multiplier | megamillions.com how-to-play, new prize matrix, 2013/2017/2025 announcements | URLs in `lottery/rules.py` |
| NY Numbers payouts | NY Lottery *Numbers Odds and Prizes* PDF | URL in `lottery/rules.py` |
| Tax rates | IRS Rev. Proc. 2025-32 & Pub 505 (2026); tax.ny.gov; NYC Comptroller | URLs in `lottery/config.py` |
| Participating jurisdictions | powerball.com, megamillions.com/Where-to-Play | URLs in `lottery/states.py` |
| Daily sales per retailer, by game (2024–) | NY Open Data, *Lottery Daily Retailer Sales (By Game)* | `xyvi-fbb9`, summed per retailer over the last 12 full months |
| Statewide daily sales, by game (2024–) | NY Open Data, same dataset | `xyvi-fbb9`, summed over every retailer per day (Ticket sales tab) |
| Lottery Aid to Education by district (2002–) | NY Open Data | `9ypc-vjiq` |
| State school aid by district (1996–) | NY Open Data, *New York State School Aid* ("Total Formula-Based Aids") | `9pb8-dg53` |
| Active liquor licences | NY Open Data, *Current Liquor Authority Active Licenses* | `9s3h-dpkz` |
| Census tracts, school districts | Census TIGER/Line 2023 | `tl_2023_36_tract`, `_unsd`, `_elsd` |
| Population, adults, poverty, income, home value | ACS 2019–2023 5-year, table-based summary file | B01003, B09021, B17001, B19013, B19025, B25077 (`data/geo/acs_ny.csv`) |
| NYC community school districts | NYC Open Data | `8ugf-3d8u` |
| Where each $1 goes; education share by game | NYS Gaming Commission 2024 Annual Report, pp. 27–28 (read from the PDF) | https://gaming.ny.gov/system/files/documents/2025/09/annualreport_2024_final.pdf |
| Map geometry | `us-atlas@3.0.1` TopoJSON (US Census cartographic boundaries) vendored at `docs/vendor/` (ISC licence) | |

## Assumptions and limits

- **Base plays only.** Power Play, Double Play, Just the Jackpot and Powerball's UK lower-tier
  prize structure (from July 2026) are out of scope.
- **Prize tables only where verified.** The current Powerball era, the 2017–2025 and 2025+ Mega
  Millions eras, and NY Numbers have prize tables. Older eras (Powerball 2009/2012, Mega
  Millions 2002/2005/2013) carry only their ball pools, which is all the frequency analysis
  needs. Some of their boundary dates are from memory. `ingest.py` rejects any draw whose
  numbers don't fit its era's pools, so a wrong boundary fails loudly on real data.
- **Draws are without replacement** within a Powerball/Mega Millions draw (5 distinct white
  balls), and **with replacement** across NY Numbers digits (each digit has its own 0–9 machine).
  The math and the chi-square correction account for this.
- **Game eras are never mixed.** Frequencies and tests run per game, per era, per ball set.
- **Cash value** is a fixed ratio of the advertised jackpot (Powerball 0.421, Mega Millions 0.430,
  from recent official jackpot/cash pairs). In reality it moves with interest rates. The
  calculator lets you change it.
- **Taxes.** All gambling winnings are taxable income, so the default view taxes **every prize**
  at flat top marginal rates (federal 37%, NYS 10.9%, NYC 3.876%). That's accurate for jackpots
  and pessimistic for small prizes won by people in lower brackets. A separate, clearly
  labelled **withholding-only view** shows what is withheld when a prize is claimed: 24% federal
  (IRS W-2G rules) plus NYS and NYC at their top rates (NYS Pub 140W), on prizes over $5,000
  only. $5,000 is a withholding threshold, not an exemption, so that view understates what you
  finally owe. (v1 wrongly treated prizes under $5,000 as tax-free; fixed in v2.)
  Out-of-state winners pay different state tax.
- **Ticket sales** per draw aren't published in one machine-readable place, so the split model
  takes ticket counts as an input. Scenarios are labelled as assumptions. The model assumes
  other players pick uniformly at random. Real players over-pick birthdays and patterns, so
  someone playing popular numbers has a *worse* split risk than shown.
- **Unverified values** (shown with an *unverified* tag on the site):
  - Win 4 payouts.
  - Quick Draw prizes for the 1–3-spot games and some 9- and 10-spot tiers.
  - Cash4Life's lifetime-prize values and most of its lower tiers.
  - Take 5's lower-tier pool shares.
  - The launch dates used in coverage notes.
  - Several older era boundaries.
- **Pari-mutuel games** (NY Lotto, Take 5): EV per $1 is the share of sales paid as prizes,
  because rollovers move money between draws without creating any. "Typical prize" per tier =
  price × pool fraction × tier share ÷ P(tier), which needs no sales figures.
- **"For life" prizes** are valued at the lump-sum cash option: about $18M and $2.2M for
  Millionaire for Life (these move with interest rates), and an assumed $7M / $1M for Cash4Life.
- **Quick Draw** history on the site lists every draw for the two most recent years only. Older
  years appear as per-number counts. Its chi-square test uses every downloaded year; the weekly
  Action downloads 2024 onward only.
- **File size limits.** Nothing over 50 MB is written to `data/`. Nothing over 20 MiB is written
  to the site (`docs/`): Cloudflare Pages rejects files over 25 MiB, and the build exits non-zero
  if any file under `docs/` is over 20 MiB. The busiest possible Quick Draw month is ~1.1 MiB.
- **Coverage, never filled.** If a dataset starts after a game began, the site says so. Missing
  midday draws and gaps are left as they are and reported.
- **Ticket sales tab.** The top half is New York's *actual* sales by game: NY Open Data
  `xyvi-fbb9` summed over every retailer per day (`data/money/ny_sales_daily.csv`, refreshed by
  the weekly Action), shown by month and for the last 12 full months. These are New York's sales
  only. "Plays" are shown only where one play has one price (Powerball $2; Mega Millions $2, then
  $5 priced by the draw a ticket was bought for; NY Lotto $0.50; Take 5, Pick 10 $1; Cash4Life $2;
  Millionaire for Life $5). Numbers, Win 4 and Quick Draw are dollars only, because the player
  picks the stake. Add-ons the dataset reports separately (Power Play, Double Play, Megaplier,
  Just the Jackpot, Quick Draw Extra, Instant Win) count as dollars, never as plays.
- **Sales estimates** (the tab's lower half: national tickets per draw for Powerball and Mega
  Millions) need jackpot and winner-count inputs that were not reachable when this was
  built, so that part shows a notice until `data/sales/*.csv` are filled in. Method (a) is off for
  Powerball and Mega Millions, because their jackpot share of sales wasn't found in an official
  source.
- **Pari-mutuel cases** (California's prize rules, rare high-liability draws) are ignored.
- **State lottery website URLs** were not reachable from the build machine. They are marked
  "link not yet verified" on the site until checked with `scripts/check_links.py`.

---

## How it works, explained

Written so you can explain every part in an interview.

### 1. Exact odds: counting, not estimating

A Powerball ticket picks 5 white balls from 69 and 1 red ball from 26. The number of distinct
tickets is

    C(69, 5) × 26 = 11,238,513 × 26 = 292,201,338

where `C(n, k) = n! / (k!(n−k)!)` counts ways to choose k items from n when order doesn't
matter. Exactly one of those wins the jackpot, so P(jackpot) = 1/292,201,338.

For partial matches you count how many tickets match *exactly* j white balls. Of your 5
numbers, j must come from the 5 winning numbers and 5−j from the 64 losing ones:

    P(j white) = C(5, j) · C(64, 5−j) / C(69, 5)

This is the **hypergeometric distribution**: sampling without replacement from a population
with two kinds of items (winning and losing numbers). Multiply by 1/26 if the Powerball must
match, or 25/26 if it must not. `lottery/math.py::tier_probability` does exactly this with
Python's `fractions.Fraction`, so the result is an exact rational number with no floating-point
error. The tests compare all of them with the official "1 in X" figures.

Example: "4 white + Powerball" = C(5,4)·C(64,1)/C(69,5) · 1/26 = 320/292,201,338 = 1 in
913,129.18, which matches the published chart to the cent.

**NY Numbers** is simpler. Three digits each drawn independently from 0–9 gives 10³ = 1,000
equally likely results. A *straight* bet covers 1 of them. A *6-way box* (three different
digits, any order) covers 3! = 6 permutations. A *3-way box* (two digits alike) covers
3!/2! = 3.

### 2. Expected value (EV)

EV is the probability-weighted average payout:

    EV = Σ over tiers  P(tier) × prize(tier)

Divide by the ticket price to get **return per $1**. The key property is *linearity of
expectation*: the EV of the whole ticket is the sum of each tier's EV, so you can add the
fixed prizes and the jackpot separately. That's why the site shows a "fixed prizes" part and a
"jackpot" part.

Mega Millions multiplies every non-jackpot prize by a random 2×/3×/4×/5×/10×. The published
odds (1 in 2.13, 3.2, 8, 16, 32) are exactly 15/32, 10/32, 4/32, 2/32 and 1/32, so
E[multiplier] = (2·15 + 3·10 + 4·4 + 5·2 + 10·1)/32 = 96/32 = **3.0**. By linearity, the fixed
prize EV is exactly three times the base table's EV. A test checks that.

The site walks EV down in four steps, each one more realistic than the last:

1. **Advertised.** The jackpot is the billboard number. That figure is the total of a 30-payment
   annuity, not money that exists today.
2. **Cash value.** The lump sum, about 42–43% of the advertised figure right now. It's the
   present value of the annuity, so it depends on interest rates.
3. **After tax.** Every prize is taxable income, so a top-bracket NYC resident loses
   37% + 10.9% + 3.876% = 51.776% of each one. The calculator's *withholding only* view applies
   only what the lottery withholds on claim (24% + 10.9% + 3.876%, on prizes over $5,000).
   That is a cash-flow number, not your tax bill.
4. **With splitting.** If other tickets also hit, the jackpot is divided (section 3).

**Break-even jackpot** solves `fixed + P(jackpot) · J · cash_ratio · (1 − tax) = price` for J.
It's the advertised jackpot at which EV reaches $1. Even this ignores splitting, and splitting
gets worse exactly when jackpots get big.

### 3. The jackpot-split model (Poisson)

Suppose N other tickets are sold, each a random pick, each winning with p = 1/292,201,338. The
number of other winners K is Binomial(N, p). When N is large and p is tiny, that is extremely
well approximated by a **Poisson distribution** with mean λ = N·p:

    P(K = k) = e^(−λ) λ^k / k!

If you win and K others do too, you get 1/(K+1) of the jackpot. Your expected share is

    E[1/(K+1)] = Σ_k e^(−λ) λ^k / k! · 1/(k+1)
               = (e^(−λ)/λ) · Σ_k λ^(k+1)/(k+1)!
               = (e^(−λ)/λ) · (e^λ − 1)
               = (1 − e^(−λ)) / λ

and P(you must share) = P(K ≥ 1) = 1 − e^(−λ). With 200M other tickets, λ ≈ 0.68, so
P(share) ≈ 50% and the expected share is ≈ 72%. The tests check the closed form against the
infinite series and against a Monte Carlo simulation of the binomial. In code, `-expm1(-λ)/λ`
is used instead of `(1-exp(-λ))/λ` because it stays accurate when λ is tiny. Plain `1 - exp(-λ)`
loses precision through *catastrophic cancellation*.

### 4. Is the lottery fair? Chi-square goodness of fit

**Null hypothesis H₀:** every ball is equally likely. Over n draws of k balls from m, each ball
is expected E = n·k/m times. Pearson's statistic measures how far the observed counts O_i are
from that:

    X² = Σ (O_i − E)² / E

Under H₀, X² approximately follows a **chi-square distribution with m − 1 degrees of freedom**.
The degrees of freedom are m − 1, not m, because the counts must sum to n·k, so once you know
m − 1 of them the last one is fixed. The **p-value** is P(a fair lottery produces an X² at least
this large). A small p-value means "this unevenness would be surprising if the draws were fair".

**The subtle part (the one most write-ups get wrong).** Pearson's test assumes each observation
lands in a cell independently. A Powerball draw puts 5 *different* balls in 5 cells, so if ball
7 is drawn, ball 8 is slightly less likely in the same draw. The counts are negatively
correlated. Working out the covariance of the indicator variables gives:

    Var(count_i) = n·p(1−p),   Cov(count_i, count_j) = −n·p(m−k) / (m(m−1)),   p = k/m

This is exactly (m−k)/(m−1) times the multinomial covariance with the same expected counts.
So the plain X² is too small by that factor, and the correct statistic is

    X²_corrected = X² · (m−1)/(m−k)      (68/64 ≈ 1.06 for Powerball)

The fix matters: without it, the test is too lenient and would under-report real bias.
`tests/test_stats.py` shows it empirically. Under simulated fair draws the raw statistic
averages m−k, the corrected one averages m−1, and exactly ~5% of corrected p-values fall below
0.05, which is what a well-calibrated test must do. A Monte Carlo p-value (simulate thousands
of fair histories and count how often they look at least this uneven) agrees with the analytic
one. For the single special ball and for Numbers digits, k = 1 and the factor is 1.

**Rule of thumb:** the chi-square approximation needs E ≥ 5 per cell. Tests below that are
flagged "small sample".

### 5. Multiple comparisons: Bonferroni

Each game × era × ball set is a separate test (around 20 in total). If you run 20 tests at
α = 0.05 on perfectly fair data, you expect about one "significant" result by luck. That's
how people "discover" biased lotteries. **Bonferroni** fixes it by requiring p < α/T for T
tests. By the union bound, P(any false alarm) ≤ T · (α/T) = α. It's conservative (it's allowed
to miss real effects) but simple and assumption-free, which suits this question.

### 6. Simulation: hot and cold numbers in fair data

`stats.simulate_fair` draws 1,000+ fair Powerball draws with a seeded RNG (k distinct balls
per draw via `argpartition` on random keys, which is a uniform random k-subset), then repeats
this for 1,000 independent histories and records:

- **Spread:** the most-drawn minus the least-drawn ball's count. In fair data this is
  routinely 30–50 draws. Every fair history has "hot" and "cold" numbers, and they're
  different every time.
- **95% band:** each ball's count is Binomial(n, k/m), so the site shades the range a single
  ball lands in 95% of the time. About 5% of bars poke out of it even in fair data.
- **Persistence:** split a history into halves and compute the Spearman rank correlation
  between first-half and second-half counts. If "hot numbers stay hot", it would be positive.
  For fair draws it centres on 0. The real data is placed inside this distribution.

This is the gambler's fallacy, made measurable: draws are independent, so a ball's past count
carries no information about its next appearance. That's why the number generator (below)
never promises better odds. The best you can do is avoid *popular* combinations, which only
changes how many people you would split with, not your chance of winning.

### 7. Data pipeline

`ingest.py` calls the **Socrata Open Data API** (`/resource/<id>.json`) with `$limit`/`$offset`
paging and a stable `$order=:id`. API field names (`draw_date`) and CSV-export headers
("Draw Date") both normalise to the same snake_case keys, so one parser handles either. Each
draw is tagged with its rule era by date. Validation then rejects:

- draws outside any era
- duplicates
- repeated white balls within a draw
- any ball outside its era's pool

That last check doubles as a test of the era boundary dates. Each run rebuilds the CSVs from
scratch (*idempotent*), so re-running never creates duplicates.

### 8. Front end

Python precomputes everything into `docs/data/*.json`, and the browser only renders it, so
there's no server and the site deploys anywhere static. D3 projects us-atlas TopoJSON with
`geoAlbersUsa` (which also insets Alaska and Hawaii). Each state is a keyboard-focusable SVG
button, and there's an equivalent plain list. The EV calculator needs live math, so `docs/js/ev.js` is a
line-for-line port of `lottery/math.py`. `tests/test_js_parity.py` runs it under Node and
asserts it matches Python to 12 significant digits, so the two can't drift apart.

### 9. More game shapes: bonus balls and keno

**NY Lotto's bonus ball** is drawn from the 53 balls left after the 6 winners. If you matched
j numbers, your other 6−j are among those 53, so P(bonus is one of yours) = (6−j)/53. Second
prize (5 + bonus) is therefore 6·1/C(59,6), and third (5, no bonus) is 6·52/C(59,6). Each ball
is equally likely to *be* the bonus (1/59) by symmetry, which is why the bonus gets its own
chi-square test.

**Keno** (Pick 10, Quick Draw): the lottery draws 20 of 80, and you pick s spots. Matching
exactly k of them is hypergeometric again, from your side this time:

    P(k) = C(20, k) · C(60, s−k) / C(80, s)

Pick 10's jackpot is 1/C(80,10) × C(20,10) = 1 in 8,911,711. A Quick Draw "0 matches" prize
exists because matching none of 10 is not that rare (about 1 in 22).

### 10. Pari-mutuel prizes

In NY Lotto and Take 5, a fixed share of each draw's sales goes into a prize pool, which is
split among the winners of each tier. Your expected return per $1 is just that share (40% and
50%), because what one draw doesn't pay out rolls into a later one. The *typical* prize in a
tier is price × pool fraction × tier share ÷ P(tier). Sales cancel out: more tickets mean a
bigger pool, but proportionally more winners to share it.

### 11. The number checker

It validates a pick against the game's rules: right count, in range, no repeats, a box play
needs two or more different digits. It then shows:

- **Exact odds.** These are the same for every valid pick. The page says so because that's
  the whole point.
- **History.** How often each chosen number came up in the current rules era, and whether the
  exact combination was ever drawn, scanning the per-year files. These counts carry no
  information about future draws (see section 6).
- **Popular patterns.** All numbers 31 or under (birthdays), runs of 3+ consecutive numbers,
  evenly spaced numbers, all the same last digit, all multiples of 5, and repeated or
  sequential digits in Numbers/Win 4. Popular picks don't lose more often. They *split* more
  often, which only matters for shared prizes: the Powerball and Mega Millions jackpots, all
  NY Lotto and Take 5 tiers, and Pick 10's capped top prize. The checker says which case
  applies.

### 12. The ticket-sales estimator

Two independent methods (`lottery/sales.py`):

- **(a) Jackpot growth.** With no jackpot winner, the next cash jackpot grows by s × sales, where
  s is the share of sales funding the jackpot (NY Lotto 0.40 × 0.75 = 30%; Take 5
  0.50 × 0.20 = 10%). So sales ≈ Δcash / s. It's skipped after a jackpot is won (reset) and
  for games where s isn't verified.
- **(b) Winner counts.** Tier i's winner count is W_i ~ Poisson(N·p_i). The log-likelihood
  Σ [W_i log(N p_i) − N p_i] is maximised at **N̂ = ΣW_i / Σp_i**, with standard error
  √ΣW_i / Σp_i. Low tiers with thousands of winners make it precise to well under 1%. Tests show
  the estimate is unbiased and its 95% interval covers the truth about 95% of the time on
  simulated draws.

The **scope** matters. Powerball and Mega Millions winners and jackpots are national, so those
estimates are *national* ticket counts, not New York's. The estimates are compared with
official sales by summing per-draw estimates over each official period and reporting the %
error and the mean absolute % error (MAPE).

### 13. Who buys: population-weighted fifths and share of income

Census tracts are sorted by poverty rate and cut into five groups holding the same number of
**adults** (not the same number of tracts), so each fifth stands for the same number of people.
Within a group, figures are ratios of sums: total sales ÷ total adults, total sales ÷ total
household income (ACS B19025). Averaging per-tract ratios instead would let a tract with 30
residents and a busy station count as much as one with 8,000 residents.

Two honest limits. Sales are counted **where tickets are sold**, not where buyers live, so
business districts look like big spenders per resident (the map says so). And tracts with fewer
than 200 adults are left out of per-adult figures. Four online "courier" agents and the
Lottery's subscription outlet ($219M a year, 2.8% of sales) sell for players anywhere in the
state; they count in statewide totals and in no neighbourhood.

### 14. The school-funding audit

*Supplement* means lottery money is added on top of what schools would otherwise get;
*supplant* means it replaces money the state would have paid anyway. Three checks:

1. **Share over time.** Lottery aid vs total formula aid each school year (`9ypc-vjiq` vs
   `9pb8-dg53`).
2. **Years lottery aid fell.** If lottery money were extra, total aid would fall with it.
3. **Offset regression.** Regress the yearly change in *other* aid on the yearly change in
   lottery aid (consecutive years only): slope −1 means every lottery dollar displaced a general
   fund dollar, 0 means it was purely extra. Ordinary least squares with a t-based 95% interval.
   With ~21 points the interval is wide, which is why the conclusion leans on all three checks
   and on how the aid is legally distributed, not on the slope alone.

Per district, lottery aid ÷ formula aid clusters tightly around the statewide share: lottery
money is paid as a slice of formula aid, not as a grant of its own.

### 15. Money flow per school district

Each retailer is placed in its school district (point-in-polygon on TIGER boundaries). The
education money a district's sales *raise* is each game's sales × that game's education share
(daily games 50.5¢, jackpot games 40.5¢, Quick Draw 30.5¢, scratch-offs 21.6¢ per $1; annual
report p. 27). That is compared with the lottery aid the district *receives*. New York City is a
single district with 43% of the state's adults, so the population-weighted fifths are computed
for the rest of the state and NYC is reported on its own.

District names differ across the three sources ("ALLEGANY-LIMES", "Allegany - Limestone",
"Allegany-Limestone Central School District"). They are matched by a normalised key: exact,
then a unique prefix (for truncated names), then a fuzzy match only within the same county,
plus a short list of hand-checked overrides. Fuzzy matching is never used without a county
(it paired "Ramapo" with "East Ramapo"). The full crosswalk is committed in
`data/geo/district_crosswalk.csv`; 99.6% of aid dollars are matched.

### 16. "You won. Now what?"

`docs/js/winnings.js` is a pure function, tested from Python through Node. Jackpot annuities
are 30 payments growing 5% a year, so the first payment is
`J × 0.05 / (1.05^30 − 1)` and they sum exactly to the advertised jackpot J. Everything is in
today's dollars (2.5% assumed inflation), with real (after-inflation) returns of 0%, 3% or 5%,
2.5% a year to keep a home, and 7% real interest once the balance goes negative. Tax is the
top combined NYC rate from `config.py`, which overstates the tax on small prizes (the page
says so).

### 17. The number generator (v4)

The owner dropped the original "never suggest numbers" rule on 2026-12-14 (`PLAN.md`, v4).
What replaced it: the site may suggest picks, but never claims a pick improves the odds,
because none can. The tab is `docs/js/picker.js`. The maths is in `docs/js/picks.js`: pure
functions, tested from Python through Node.

- **Suggestions.** Random picks come from `crypto.getRandomValues`, using a partial
  Fisher-Yates shuffle, so every combination is equally likely. "Avoid popular patterns"
  re-draws until none of the checker's patterns match. Hot and cold use the counts from draws
  *before* the replay period, so the wallet never benefits from hindsight.
- **Virtual wallet.** The ticket is checked against every real draw in the period. Prizes are
  added back to the wallet, and it stops when it can't afford a play. The win table puts each
  tier's count next to `plays × probability`, so luck and odds sit side by side.
- **True vs. past-draw odds.** For a number drawn c times in n draws, the "odds from the past"
  are 1 in n/c. The true chance is k/N for every draw. The gap is sampling noise and shrinks
  as n grows.
- **Hot/cold test.** This is a walk-forward test. Before each draw, take the k numbers drawn
  most (least) often in the previous 50 draws and count how many the next draw contains.
  Under fair draws the count is hypergeometric:
  - mean k²/N;
  - variance k·(k/N)·((N−k)/N)·((N−k)/(N−1)).
  The page reports whether the real average is within two standard errors. On the real
  Powerball draws since 2015, hot and cold picks both average about 0.36–0.38 matches per
  draw. Chance gives 0.362 ± 0.030, so neither beats it. Ties are broken at random, so the
  exact figures move a little from run to run.

### 18. Testing strategy

- **Against an external oracle:** every tier's odds vs the lottery's published odds.
- **Against independent methods:** closed form vs series vs Monte Carlo (split model);
  analytic vs Monte Carlo p-values; EV by explicit ticket counting.
- **Statistical calibration:** a correct test must reject ~5% of fair data at α = 0.05.
- **Invariants:** probabilities over all outcomes sum to exactly 1; each EV step can only go
  down; at the break-even jackpot, EV = $1.
- **Ingest on fixtures** in both source formats, including deliberately broken rows.
- **v3:** ACS parsing and sentinels, point-in-polygon, ring orientation for D3, retailer-sales
  tidying (prizes are never counted as sales), name matching that must not pair different
  districts, population-weighted fifths, the offset regression recovering a known slope of −1,
  and the role-play engine (annuity payments sum to the jackpot; broke in the right year).
- **v4:** the number generator engine: uniform random picks, "uncommon" picks never matching a
  popular pattern, hot/cold from history only, wallet totals against a hand count, the wallet
  running out on the right date, Mega Millions' average multiplier, and the hot/cold test
  matching chance on simulated fair draws.

---

## Deploying

The site is the `docs/` folder at the repository root. It needs a static host connected to
`main`. **GitHub Pages is the live host** (since 2026-12-12); Cloudflare Pages is an alternative.

- **GitHub Pages (live):** Settings → Pages → Build and deployment → Source: *Deploy from a branch* →
  Branch: `main`, folder `/docs` → Save. Served at <https://jonathansewe.github.io/lottery-economics/>
  (all paths are relative, so the subfolder works; `docs/.nojekyll` makes Pages serve files as-is).
  Each deploy shows up as a *pages build and deployment* run in the Actions tab.
- **Cloudflare Pages:** Workers & Pages → Create → Pages → Connect to Git, production branch
  `main`, **no build command**, build output directory `docs`; add a custom domain if wanted.
  Every push to `main` redeploys.
- Data updates: the **Ingest NY draw data** GitHub Action (weekly, or *Run workflow* from the
  Actions tab) rebuilds `docs/data/` and pushes it to `main`, which triggers the redeploy.
- Manual update on your own machine: `python -m lottery.build --ingest --qd-since 2024`, commit
  `data/`, `docs/data/` and `README.md`, push.
- Any static host works: `docs/` is self-contained apart from the D3 and topojson-client scripts from jsDelivr (the map geometry is vendored in `docs/vendor/`).

---

Not affiliated with any lottery. Educational only. Data: NY Open Data, NYC Open Data, US Census Bureau.
