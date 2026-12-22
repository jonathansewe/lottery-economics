# Ticket-sales inputs

The estimator in `lottery/sales.py` reads these three files. Jackpot and official-sales files ship with headers
only: do not invent missing values. Add one row per fact,
with the page you read it from in `source_url`.

| File | Columns | Where to find it |
|---|---|---|
| `jackpots.csv` | `game,draw_date,jackpot_cash,jackpot_won,source_url` | Cash jackpot per draw and whether it was won: nylottery.ny.gov past results (NY Lotto, Take 5); powerball.com / megamillions.com draw results |
| `winners.csv` | `game,draw_date,scope,tier,winners,source_url` | Winners per prize tier. `scope` = `national` (powerball.com / megamillions.com results) or `NY` (nylottery.ny.gov results). `tier` uses `white+special` keys, e.g. `3+1`, `5+0`; NY Lotto `6+0`, `5+1`, `5+0`, `4`, `3`; Take 5 `5`, `4`, `3`, `2` |
| `official_sales.csv` | `game,period_start,period_end,scope,sales_dollars,source_url,expected_draws,base_play_only` | NY Lottery annual financial reports (sales by game, fiscal year April-March), e.g. https://edit.nylottery.ny.gov/sites/default/files/2025-07/Final_NYSL_FS_2025.pdf |

`game` is one of: `powerball`, `mega_millions`, `ny_lotto`, `take5`.
Dates are `YYYY-MM-DD`. Then run `python -m lottery.build`.

## Verified sample (December 2026)

The file `winners.csv` now contains the three national Powerball draw tables for
October 26, 28 and 31, 2026. Each row combines the regular and Power Play
winner columns from the linked official result page (one entry in the base
drawing per play). Double Play is a separate drawing and is excluded. A basic
model of the winning tiers estimates base plays, not physical tickets or sales
dollars. The numerical confidence limits describe only the Poisson model, not
bias from patterns in the numbers people choose. We do not show a measured
error for these draws without matching national base-play reports.

The official-sales schema also requires `expected_draws`, an independently
verified complete draw count for that reporting window, and `base_play_only`,
which must be true to certify that sales exclude add-ons. No comparison is
computed across tariff/rule changes, unequal scope, or missing draw coverage.
New York Open Data's retailer series remains an independent, business-date
sales series rather than an official national draw benchmark.

## What qualifies as a benchmark

Use draw-level base-play sales for the same game, draw dates, selling jurisdictions
and prize populations as the modeled counts. Do not fill national benchmark rows
from a forecast, a retailer sales month, a state-only report, gross sales including
add-ons, or a historical worksheet without a verified sales-column definition.
For a state-only methodology check, keep it separate from the published national
examples: the official [Texas daily draw report format](https://www.texaslottery.com/export/sites/lottery/Documents/Draw_Sales/20261026_pb.txt)
lists regular sales separately from Power Play sales; sum regular winning plays
and unscaled Power Play winners once per tier. Do not count payout multipliers
as additional winning plays. A few comparisons from one state are not a national
accuracy test and a model-only interval is not an error guarantee.

The [grand-prize estimate worksheet](https://www.texaslottery.com/export/sites/lottery/Documents/jackpotestimates/pb20261104.pdf)
is a lead, not the national benchmark: it includes past and projected draws and
does not establish the exact cutoff, jurisdiction set and add-on treatment in its
sales field. Keep national comparison rows empty while those details are unresolved.
