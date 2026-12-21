# NYC tract map provenance audit (2026-12-19)

Checked the frozen release at `72406b4`. Each of its 2,324 displayed tract IDs
joins a tract-level entry in the committed ACS snapshot. Poverty, household
income and owner-occupied home-value estimates follow the [Census ACS
2019–2023 five-year tables](https://www.census.gov/data/developers/data-sets/acs-5year.html);
home value is [B25077](https://api.census.gov/data/2023/acs/acs5/groups/B25077.html),
not the median of home transactions. Geography is Census TIGER/Line 2023,
simplified after the point-to-tract joins for browser display.

| Layer / field | Source/date | Audit result |
| --- | --- | --- |
| Retailers and reported sales | [NY Open Data daily retailer sales](https://data.ny.gov/d/xyvi-fbb9), Dec. 1, 2025 through Nov. 30, 2026; addresses matched before aggregation | 5,938 displayed dots; aggregate tract and point counts reconcile. Sales are for store locations, not customer residences. |
| Off-premises licensed premises | [NYS active-license records](https://data.ny.gov/d/9s3h-dpkz), captured Dec. 15, 2026; filtered to eligible off-premises class codes | 8,215 records across 1,913 displayed tracts. There are 1,487 liquor/wine-store dots; they are a subset, not the total across classes. |
| Poverty, income and home values | ACS 2019–2023; tract GEOID join | 85 poverty, 132 income, and 388 home-value values unavailable. Treat these as missing, never zero or sale-price data. |
| Sales per adult | Store-window sales divided by ACS adults, shown only for tracts with at least 200 adults | 116 values not shown under the threshold; a separate 516 displayed values are actual zero sale aggregates. |
| Community school district shapes | [NYC Open Data](https://data.cityofnewyork.us/d/8ugf-3d8u); display layer only | 33 shapes represent 32 unique IDs (ID 10 occurs in two features). No assignment or fiscal allocation follows from this map. |

A successful off-premises layer uses zero for a tract with no matching records;
a failed layer request is unavailable, not all zero. Empty or zero-only metric
domains do not create invented palette ranges. For a keyboard smoke test,
open NYC map, tab to the borough selector, select Queens, and select tract 34
(ID `36081003400`): the release contains three mapped retailers and six
off-premises records, including one liquor/wine store. Check the details with
the map canvas unavailable as well. This is a frozen regression sample, not a
claim about current business or license status. Physical-phone testing remains.
