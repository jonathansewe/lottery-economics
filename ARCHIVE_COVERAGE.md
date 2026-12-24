# Draw archive coverage ledger

Snapshot checked **2026-12-19 UTC** against the released index at
[`72406b4`](https://github.com/jonathansewe/lottery-economics/blob/72406b4a96dc7bacb959f76cc5cf8541f49e188c/docs/data/draws/index.json).
The public HTTP archive index matched that file byte-for-byte. The latest
archive file for each game contained the indexed last date. This is a dated
audit, not live coverage or a claim that the archive is complete.

| Game and official state source | Bundled first–last | Bundled rows | Official source first–last at check | Longest interval between bundled **dates** |
| --- | --- | ---: | --- | ---: |
| [Powerball](https://data.ny.gov/d/d6yy-54nr) | 2010-02-03 to 2026-12-12 | 2,037 | 2010-02-03 to 2026-12-16 | 4 days |
| [Mega Millions](https://data.ny.gov/d/5xaw-6ayf) | 2002-05-17 to 2026-12-11 | 2,565 | 2002-05-17 to 2026-12-18 | 4 days |
| [NY Numbers](https://data.ny.gov/d/hsys-3def) | 1980-09-02 to 2026-12-13 | 25,959 | 1980-09-02 to 2026-12-18 | 2 days |
| [Win 4](https://data.ny.gov/d/hsys-3def) | 1981-07-21 to 2026-12-13 | 25,136 | 1981-07-21 to 2026-12-18 | 5 days |
| [NY Lotto](https://data.ny.gov/d/6nbc-h7bj) | 2001-09-12 to 2026-12-12 | 2,635 | 2001-09-12 to 2026-12-16 | 7 days |
| [Take 5](https://data.ny.gov/d/dg63-4siq) | 1992-01-17 to 2026-12-13 | 12,786 | 1992-01-17 to 2026-12-18 | 7 days |
| [Pick 10](https://data.ny.gov/d/bycu-cw7c) | 1987-01-12 to 2026-12-13 | 14,535 | 1987-01-12 to 2026-12-18 | 3 days |
| [Quick Draw](https://data.ny.gov/d/7sqk-ycpk) | 2025-01-01 to 2026-12-13 | 249,473 | 2013-01-01 to 2026-12-18 | 1 day |
| [Cash4Life, retired](https://data.ny.gov/d/kwxv-fwze) | 2014-06-16 to 2026-02-21 | 2,949 | 2014-06-16 to 2026-02-21 | 7 days |
| [Millionaire for Life](https://data.ny.gov/d/a4w9-a3tp) | 2026-02-22 to 2026-12-13 | 295 | 2026-02-22 to 2026-12-18 | 1 day |

## How to interpret gaps

- **Refresh lag:** All nine active official series extended past the current
  bundle on the check date. The weekly ingest had not yet run for Dec. 21.
  Verify its matching Pages deployment and one fresh draw before classifying
  this as anything other than lag.
- **Intentionally not bundled:** Quick Draw is split into recent downloadable
  months and an older single-day official lookup. The summary snapshot includes
  2024. The older official lookup also supports earlier dates; a direct bounded
  query for 2013-01-01 returned 299 official records (IDs 1253842–1254140).
  None of those historical records is synthesized or added to the bundle here.
- **State-source gaps or old schedules:** The longest observed intervals include
  NY Lotto 2017-06-07 to 2017-06-14, Pick 10 1987-01-16 to 1987-01-19, and
  Cash4Life 2018-06-25 to 2018-07-02. Bounded searches of those same official
  datasets returned no intervening records. That does not prove a missing draw
  or confirm a schedule change; check dated official schedules or alternate
  official records before backfilling. Do not infer earlier launches or counts.
- **Unavailable source:** If official lookup fails, record the outage separately.
  A fetch failure, a successful empty response, an intended historical cutoff
  and a confirmed historical omission are different. Never treat a connection
  failure as evidence that no draw occurred.

## Reproduce

1. Run `python scripts/audit_archive.py` to recompute counts, byte lengths,
   date boundaries and longest intervals over the files listed in the index.
2. Add `--official` for official first/last and source row counts. These are
   source rows, not necessarily draws: a Numbers, Win 4, or Take 5 source row
   can contain separate drawing sessions. Numbers and Win 4 share one dataset;
   official bounds are filtered to rows with at least one game-specific field.
3. Compare the ingest commit, Pages deployment and visitor-facing JSON
   separately. Confirm a recent draw in the date-specific checker as a visitor.
   This ledger validation does not test every official number or certify
   real-device browser behavior.

HTTPS remains a separate release check; no data or site content was changed by
this audit.
