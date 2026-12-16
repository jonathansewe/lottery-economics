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
