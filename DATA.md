# Data and methods

## Overlap and decisions

For each security or other exposure, take the smaller of the two portfolio weights. The sum over all positions is full overlap. The short reports give lower and upper bounds on that sum. Both methods see identical positions. Using rank caps each unreported weight by the smallest reported weight of its own portfolio. Ignoring rank removes that cap while retaining both budgets.

For limit τ, the decision is **within** if the upper bound is at most τ and **above** if the lower bound exceeds τ. In all other cases it is **unresolved**. An exact weight uses the ratio of an integer amount to its portfolio total. The code compares exact ETF depths using integer cross-products. The tables read the exported fractions and allow a numerical tolerance of 1e-9 on linear-program results for rounded weights.

## Inputs and samples

The [manifest](sources.csv) is the authoritative list of URLs for this reconstruction. A date in the filename of an SEC archive describes a filing window. The report date determines the sample.

| Source | Observation date | Unit and selection | Comparisons |
| --- | --- | --- | ---: |
| [BlackRock iShares](https://www.ishares.com/us/products/etf-investments) | 31 December 2025 | 21 equity ETFs, all distinct pairs | 210 |
| [FDIC Summary of Deposits](https://www.fdic.gov/bank-financial-reports/summary-deposits) | 30 June 2024 and 2025 | 30 qualifying banks per date | 870 |
| [SEC Form N-MFP](https://www.sec.gov/data-research/sec-markets-data/dera-form-n-mfp-data-sets) | 31 December 2024 and 2025 | 7 and 15 qualifying prime funds | 126 |
| [Treasury MSPD Table 3](https://fiscaldata.treasury.gov/datasets/monthly-statement-public-debt/mspd-table-3-marketable) and [New York Fed SOMA](https://www.newyorkfed.org/markets/soma-holdings) | 31 January and 31 July 2024, 30 April and 31 December 2025 | Nominal bills, notes, bonds and the combined portfolio at each Wednesday month-end | 16 |

**Equity ETFs.** Retain positive Equity market values, sum by ticker and security name, normalize in cents and sort by descending value, breaking ties with that pair of fields. The public export contains 6,934 retained fund-security positions and 2,526 distinct keys. The keys differ from those in the original identifier-based extraction. All three first ties in these public portfolios occur beyond the depths needed to decide the 50% comparison. The two-decimal experiment rounds percentage weights to the nearest 0.01 percentage point and permits true values within 0.005 percentage points of each displayed weight. The largest overlap is solved with SciPy's HiGHS linear programming interface. Every reported lower edge in the sample is positive.

**Bank deposits.** The FDIC API files are pages sorted by branch identifier. Code checks uniqueness, year and record count. Aggregate positive branch deposits in thousands of dollars by certificate and county FIPS across the 50 states and DC. Select the 30 banks with the largest totals among those with deposits in at least 11 counties. Each pair is compared only within the same June snapshot.

**Prime funds.** Join submission, series and securities records by accession number. Retain non-feeder prime series. Group positive values excluding sponsor support by issuer Legal Entity Identifier (LEI) and instrument type. Eligible instruments are certificates of deposit, non-negotiable time deposits and three separate commercial paper classes (financial, non-financial and asset-backed). Retain series with at least 11 groups whose LEIs pass format and check-digit tests and whose combined value covers at least 90% of eligible value. Normalize over the identifiable groups. Series codes identify portfolios. Passing a check digit does not establish registration status.

**Treasuries.** Use the non-null amount outstanding for each nominal CUSIP, converting millions of dollars to dollars. Avoid double counting reopened issues. Subtract the Federal Reserve's par amount from the outstanding amount of each issue to obtain the outside portfolio. Normalize the two sides separately within each class and in the combined case. The finite catalog contains outstanding issues in the comparison. All other samples permit unrestricted additional positions.

## Data dictionary

- `data/etf-intervals.csv` has 840 rows, one per ETF pair at each depth 3, 5, 10 or 20. The lower bound is shared across both rank assumptions. The two upper bounds distinguish `ignored` and `used`. The `rounded_` fields apply to displayed percentages.
- `data/etf-depths-all.csv` has 1,680 rows for the 210 pairs and eight limits. Depth is the first common disclosure count giving a decision. A fund with fewer positions reveals all of them. `positions_saved` counts the difference in positions actually inspected across both funds.
- `data/pair-depths.csv` contains the 210 rows at 50% with the exact ten-position bounds used in Figure 1. Figure 2 counts all pairs with decisive depth at most the horizontal coordinate. The median paired difference in depth (27.5) and the median saving in inspected positions (54) use different units. Neither is the difference between the two marginal medians.
- `data/other-intervals.csv` contains 1,012 same-date comparisons. A blank catalog size denotes unrestricted additional positions. The portfolio identifiers are FDIC certificates, SEC series IDs or the two sides of an issue class. Fields ending in `_a` and `_b` refer to the two portfolios. `full_overlap` always uses the full normalized portfolios.
- `reference/appendix.csv` holds the study's comparison values, used only after calculation. For each table identifier the ordered fields after the limit correspond to the columns in the matching file in `tables/`. S5 and S6 use five numerical fields, leaving seven blank.

## Validation

`code/generate.py` checks that complete overlap is in the feasible interval and that ranking can only narrow that interval. `code/tables.py` verifies all 48 appendix rows, the non-equity decisions and consistency of the figure data. `code/validate.py` enumerates pairs of positive ranked reports on up to four labels with portfolio totals of six units. It also checks selected cases against event-subset formulas and a direct linear program, then tests the two catalog sizes in the worked example. These are finite numerical checks of the implementation.
