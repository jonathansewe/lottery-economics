# NY school aid reconciliation (2026-12-19)

This is a source-and-period audit of the released tables, not a claim that
lottery revenue increased or displaced a particular amount of school funding.

## Three distinct measures

1. **State fiscal-year cash flows.** The FY 2026 financial plan reports
   [FY 2025 actual gaming receipts](https://www.budget.ny.gov/pubs/archive/fy26/en/fy26fp-en.pdf#page=172):
   $2.523B from traditional lottery and $1.080B from video lottery terminals
   (VLTs). Its [school-aid actuals](https://www.budget.ny.gov/pubs/archive/fy26/en/fy26fp-en.pdf#page=106)
   show $2.807B Lottery Aid and $1.096B VLT Lottery Aid out of $35.290B in
   State Operating Funds school aid. This is April 2024–March 2025. The
   spending line has other transfers and is subject to appropriations.
   Do not subtract receipts from spending to calculate unaccounted dollars.
2. **School-year allocations and enacted formula aid.** Compare
   [district lottery allocations](https://data.ny.gov/d/9ypc-vjiq) with
   [Total Formula-Based Aids](https://data.ny.gov/d/9pb8-dg53) for the same
   July-to-June period. There are 23 common years (2002–03 to 2025–26 only
   with both inputs); 2010–11 lacks a formula-aid record in the snapshot
   and is not interpolated. Latest comparable year 2025–26: lottery
   allocations **$3,722,098,993.94** / enacted formula aid
   **$37,112,869,699** = **10.03%**. These are not FY 2025 cash flows.
3. **Modeled education revenue near retailers.** The map's store totals
   are for 2025-12-01 through 2026-11-30 and allocate revenue by the
   selected published game mix shares. Retailer addresses do not identify
   buyers, their home districts, or the ultimate aid destination. Do not
   join these store sales to the state cash-flow table or call the local
   comparison reimbursement.

## Crosswalk and coverage

- The committed crosswalk maps lottery's county-and-name records into state
  BEDS codes and then, separately, Census TIGER geometry. These joins do
  not change the statewide total. For 2025–26, 665 districts with a
  positive formula-aid denominator accounted for **99.64%** of allocation
  dollars; **$13,393,701.16** was not in that usable join. Approximately
  **$39.02M** did not map to a TIGER geometry, a different omission.
- NYC is a single state-aid row (BEDS `300000`), mapped in the crosswalk
  to the Census school district `3620580`. The committed rows reconcile
  $1,395,917,661.04 of lottery allocations and $14,267,413,577 of formula aid.
  The [32 NYC community school districts](https://www.ibo.nyc.gov/assets/ibo/downloads/pdf/education/2025/2025-december-a-slow-start-limited-progress-in-first-years-towards-class-size-compliance.pdf#page=24)
  are a display boundary layer. They do not provide 32 allocations or
  justify distributing the citywide total.
- Exact Nassau names corroborate Valley Stream 13 and 30 as review
  candidates; a blind normalized-name override is unsafe. For example,
  do not reinterpret unmatched “Valley Stream 25” as BEDS `280225`
  just from its suffix: the same-year formula table lists Merrick for
  that code. Do not modify the crosswalk without verifying the active
  records in both sources and rebuilding downstream geometry and summaries.

Reproduce from the committed `data/money/lottery_aid.csv`,
`data/money/state_aid.csv`, `data/geo/district_crosswalk.csv` and
`docs/data/money/summary.json`. The reconciliation test checks the snapshot,
the omitted year, two independently unmatched measures and NYC's distinct
identifier. This work does not reassign aid or change reported values.
