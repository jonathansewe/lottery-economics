# Lottery Economics handoff

## Batch 1 — Editorial homepage (2026-12-16)

The homepage now leads with the statewide allocation of one ticket dollar. Existing modeled player returns, calculators, maps, history, checker and wallet are still accessible. The national map and long assumptions open on demand; the New York games panel has a direct entry point. Layout uses readable static controls with no new dependency, tracker, account or money flow. Income and aid explanations distinguish where tickets sell from where people live, and evidence from causal claims.

Evidence: local Chromium preview rendered all five dollar categories; opening the national map rendered an SVG and opening New York displayed the existing game tabs. Mobile Safari and custom-domain HTTPS remain unverified. The Pages origin redirected to the custom HTTP URL which served the site; the custom HTTPS URL returned HTTP 503 in this environment. No DNS, Pages settings, secrets, production deployments or main-branch changes.

Next: reconcile primary-source rule/era evidence and EV display; then archive, checker, generator, sales validation, wallet, winnings, schools, and NYC map/release checks per the ten-batch roadmap. Do not infer missing prize tables, draws or inputs. Keep production changes separate; a main merge triggers Pages.

Automated check: 181 passed, 2 skipped; git diff whitespace check passed.

## Batch 2 — Odds and EV wording, first pass (2026-12-16)

- Replaced actual-tax language with illustrative top-rate and estimated-withholding labels on the homepage, EV calculator, and New York comparison table. Documented example cash and ticket assumptions, and corrected the above-break-even message so it never calls a gain a negative loss.
- Checked the [IRS W-2G instructions](https://www.irs.gov/instructions/iw2g) for the federal wager subtraction and [NY Publication 140-W](https://www.tax.ny.gov/pdf/publications/income/pub140w.pdf) for proceeds and residency distinctions. The model still applies rates to gross prizes, ignores backup withholding and uses an above-threshold jackpot approximation. Do not interpret it as claim proceeds or a personalized tax bill.
- Official public Win4 and Take 5 routes returned a page shell in direct source checks; search extracts are insufficient to certify the full payout table and era-specific rules. Preserve existing unverified markers and audit Quick Draw, Win4 and Take 5 payout/era gaps before claiming comprehensive verification. Numerical exports and game rules unchanged.

Verification: 182 passed, 2 skipped; syntax and whitespace checks passed. Chromium preview verified the default loss, switching to estimated withholding, opening the source disclosure, and a synthetic above-break-even result.

### Batch 2 source-table review

The [Gaming Commission's June 2026 rules](https://gaming.ny.gov/system/files/documents/2026/06/new-york-state-gaming-commission-rules-chapter-iii-lottery-updated-2026-06.pdf) confirm the five modeled Win 4 straight/box entries (§5010.4(a)), Take 5's 20/30/50 division of its cash pool and separate free play (§5012.4), and the nominal Quick Draw base payouts for spots 1–10, including zero-match prizes and the top-tier liability cap (§5013.4). Current table verification never verifies prior eras or a specific ticket's payout. Some options and all claim decisions are out of scope. Take 5 models the maximum pool fraction, not a guaranteed average, and the withholding model remains an approximation.

Verification: 184 tests passed, 1 skipped. JS syntax and whitespace checks passed. The served JSON matches regenerated outputs for the three reviewed games; all unrelated entries are unchanged.

## Batch 3 — Historical coverage and older Quick Draw (2026-12-16)

Archives now distinguish records bundled on the site from the source dataset's coverage. Quick Draw opens one recent month at a time and offers a day-by-day lookup for earlier dates, from 2013-01-01 until the first bundled month. The state reported 1,403,439 rows before 2024; do not copy them into the public site bundle or imply the archive has every scheduled draw. The reader must initiate the bounded HTTPS request; it sends the selected date to NY Open Data without credentials or referrer. No historic records were fabricated. Source outage, invalid data and no returned results are distinguished from a claim there was no draw. The weekly ingest and recent export window remain unchanged.

Tests: 186 passed, 1 skipped. Chromium preview showed 4,563 records in the newest bundled month and 299 state-source rows on 2013-01-01, with CSV enabled. A separate source/API check parsed 351 rows for 2024-12-31. Next: era-aware historical checker and claim disclaimer; older day lookup is currently history-only. No main merge or deployment.

## Batch 4 — Number checker by exact draw date (2026-12-16)

The optional date uses the rule set documented for that date, including earlier ball ranges and the Cash4Life retirement / Millionaire for Life launch. An exact-date request uses one archive file or, for eligible older Quick Draw dates, the same date-only public lookup as the History tab. Results show partial and full number matches; they never determine claim eligibility or payouts. Dates without comparable verified records are reported as unavailable, not as losing tickets or canceled draws. Undated Quick Draw summary searches the latest bundled month to avoid loading tens of megabytes for one answer.

Verification: 189 tests passed, 1 skipped. Chromium matched Powerball's archived 2010-02-03 result under the historical 59/39 matrix, showed no records on 2010-02-04 using keyboard submit, and compared 299 Quick Draw rows from NY Open Data for 2013-01-01. Model matrices are from the existing versioned game catalog; this work did not re-source every historical boundary or payout. No main merge or release. Next: finish generator coverage for current NY games, with equal-odds disclosure and no purchase flow.

## Batch 5 — Number generator for all nine current draw games (2026-12-16)

Added browser-only random suggestions for NY Numbers, Win 4, Pick 10 and Quick Draw. Ordered digit strings preserve repeats and leading zeros; Pick 10 generates ten distinct numbers; Quick Draw accepts one through ten spots. The latter two show the chance of matching all selected spots, not the chance of any prize. Same-game and same-play-type picks have equal odds. No ticket purchase, account or archive request for these four modes; wallet replay remains available for the original five games only. Retired Cash4Life remains available in the historical checker, not the generator.

Verification: 192 tests passed, 1 skipped. Chromium exercised all four new games, including a Win 4 pick with a leading zero and Quick Draw with seven spots, then verified the existing Powerball wallet still rendered. Next: distinguish reported New York sales from modeled national estimates and validate units/assumptions. No merge or deployment.

## Batch 6 — New York reported sales versus national play estimates (2026-12-16)

The Ticket Sales view now keeps reported NY retailer dollars by business month separate from modeled national plays per draw. It includes three Powerball examples from the official multi-jurisdiction results for October 26, 28 and 31, 2026; the base and Power Play winner columns are combined once per eligible play. No matching reported national per-draw sales were verified, so no real-world error is displayed. The engine only compares a complete same-scope period with a single known price and a benchmark excluding add-ons. The model is not a prediction and the existing NY monthly figures were unchanged.

Verification: 193 tests passed, 1 skipped. Chromium displayed all three estimates with official source links, the no-benchmark disclosure, and the Mega Millions NY monthly chart after switching games. No deploy or merge. Next: virtual-only replay budget and modeled payout disclosures.

## Batch 7 — Virtual wallet budget and payout accounting (2026-12-16)

Replay now uses a bounded simulated budget in dollars and cents, including zero, and stops at the first unaffordable archived draw. The unlimited mode was removed from the interface. Free plays count as rewards but never become wallet cash or fund a future play. An unknown jackpot is flagged and the replay stops rather than guessing a credit and continuing. Shared cash prizes and unavailable Mega Millions multipliers use clearly labeled model assumptions. The tier table is collapsible and reports only the draws replayed. No account, payment or real wager.

Verification: 195 automated tests passed, one skipped (including free-play-only and jackpot-stop cases). Chromium tested zero and $1.50 Powerball budgets with no plays, then $2.01 with a known manual pick: one $2 replay, $0.01 left and a stop at the next draw. No main merge or deployment. Next: educational winnings scenarios with sourced state/local and federal distinctions.

## Batch 8 — Winnings and residency, without a tax quote (2026-12-16)

The winnings view leads with a published New York Powerball example ($256 million advertised annuity or $123.5 million cash). It shows the estimated first annuity payment and illustrative federal withholding, not the actual winner's tax or a take-home quote. The same NY-issued ticket is compared for an NYC resident, a New York resident outside NYC, and a resident of another U.S. state. NY sourcing and NYC residency are different questions. Notes link directly to Powerball, IRS W-2G instructions, New York's nonresident return instructions and state lottery guidance. Yonkers, moves, other home states' rules, tickets sold outside NY and special tax status are not used to compute a personalized number. The existing spending role-play stays separate, collapsed until opened, and labels its flat top-rate assumption.

Verification: 196 automated tests passed, one skipped. Desktop Chromium verified the main comparison, jurisdiction details, keyboard prize change with retained focus, fixed-prize payout lock, chart, and preservation of the choice after closing and reopening. A 320px browser fixture (305px usable width) stacked the comparison and rendered the opened chart without horizontal overflow within the section. No physical phone verification, main merge or deployment. Next: audit public school funding and reconcile receipts with aid spending without implying causation.

## Batch 9 — School funding evidence (2026-12-16)

The state fiscal-year ledger cites the FY 2026 Enacted Budget Financial Plan actuals (FY 2025, PDF pages 106 and 172): traditional lottery and VLT gaming receipts are $2.523B and $1.080B; Lottery Aid and VLT Lottery Aid spending are $2.807B and $1.096B, respectively, out of $35.290B of State Operating Funds school aid. The Lottery Aid spending line includes transfers and spending is capped by appropriations, so this is not a dollar-for-dollar reconciliation or evidence about what the legislature would spend without lottery revenue. School-year history uses the separate July-based lottery and formula aid datasets. District figures distinguish observed allocations from modeled later retailer sales and keep NYC's state-aid district separate from its community school map boundaries. Sales divided by area income no longer imply local household spending.

Verification: 198 tests passed, one skipped. Recomputed the full shared school-year series from checked-in state snapshots; 2025–26 matches $3.722B lottery aid and $37.113B formula aid. Chromium verified the fiscal ledger, lazy history and district charts (636 analyzed districts), dates, keyboard controls, and NYC switch. No main merge or deployment. Next: NYC map layers, access paths and release checks.

## Batch 10 — NYC map and release candidate (2026-12-16)

The NYC map opens on demand, starts without point or district clutter, and supports borough/tract selection independently of the picture. Retained retailer dots, liquor/wine-store dots, and community school district outlines; added a tract-level off-premises alcohol license count layer using the existing December 15 state snapshot and the same TIGER tract join. It contains 8,215 mapped records including grocery/drug-store beer and liquor/wine store classes, not bars and restaurants. The frozen snapshot has 2,324 tracts, 5,938 mapped lottery retailers, 1,487 mapped liquor/wine stores and 32 district identifiers (33 geometry features). Census home values are owner-occupied estimates, not sale-price observations. README findings no longer describe area-sales ratios as residents' spending. The NY deep-dive link now honors early activation and direct URLs.

Desktop Chromium verified the map layers, counts, Queens tract 34 selection, home-value coloring, and all four NY history/checker/generator/sales tabs. A 320px iframe caught an oversized filter selector; after the fix both the map section and page fit without horizontal overflow, the district toggle works with Space, and a tract is readable through the list. Direct NY deep links verified. Counts are reconciled against the bundled map outputs; no physical phone verification. Direct custom HTTPS returned HTTP 503, HTTP returned 200, and GitHub Pages redirected to the HTTP custom URL. No DNS or hosting changes, no main merge or deployment. See RELEASE_CHECKLIST.md for production gates.

Full stacked local suite: 201 tests passed, one skipped; JavaScript syntax and whitespace checks passed. Check the exact draft head in GitHub Actions before handing off the candidate.

## Next-cycle Batch 3 — Archive coverage (2026-12-19)

`ARCHIVE_COVERAGE.md` records the official and bundled range for every archived
game, including retired Cash4Life. The read-only `scripts/audit_archive.py`
reconciles every indexed draw file and optionally checks official source
extents; it never rebuilds a snapshot. Added tests for index mismatch and the
distinction between an empty official response and an outage. All three new
audit checks passed locally; 106 existing focused checks passed, one skipped.
Public HTTP index was byte-identical to the released commit; its latest files
matched all ten recorded end dates. Historical Quick Draw source sample returned
299 rows for 2013-01-01. No archive rows changed.

Still due: next ingest-to-Pages verification, signed-in Pages HTTPS diagnosis,
real-phone browser acceptance, and evidence-backed historical backfill.
