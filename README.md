# Portfolio overlap from ranked holdings

Replication data and code for *What can top holdings tell us about shared financial exposures?* by [Nam Anh Le](https://orcid.org/0009-0005-0265-3122), National Economics University.

For an investor checking a 50% overlap limit, knowing that a fund disclosed its **largest** holdings can change the decision. In the sample of 210 U.S. equity ETF pairs on 31 December 2025, the median number of positions required per fund falls from 77 to 15. At 20 positions per fund, using rank settles 143 comparisons versus 39 when rank is ignored.

![Cumulative share of 210 ETF pairs for which the available information settles the 50% overlap decision. Median depths are 15 with rank and 77 without rank.](figures/Fig2-disclosure.png)

## Reproduce the results

Run the commands from this directory with Python 3.14 and assertions enabled. A virtual environment is recommended. The dependency versions used for this release are in [requirements.txt](requirements.txt).

```sh
python -m pip install -r requirements.txt
python code/tables.py
python code/figures.py
python code/validate.py
```

These three programs run offline after installation. They rebuild the tables and figures from the included pair-level data and independently check small examples of the mathematical bounds. CSV files use decimal fractions for overlap and percentage points for thresholds marked `limit_pct`.

| Manuscript result | Pair data | Reproduced output |
| --- | --- | --- |
| Table 1 and Tables S1–S4 | [ETF overlap intervals](data/etf-intervals.csv) | [Table 1](tables/table1.csv), [S1](tables/S1.csv), [S2](tables/S2.csv), [S3](tables/S3.csv), [S4](tables/S4.csv) |
| Tables S5–S6 | [First decisive depths at eight limits](data/etf-depths-all.csv) | [S5](tables/S5.csv), [S6](tables/S6.csv) |
| Figures 1–2 | [ETF comparisons at 50%](data/pair-depths.csv) | [IYW and IJR](figures/Fig1-overlap.pdf), [distribution of disclosure depths](figures/Fig2-disclosure.pdf), [step function values](tables/decision-cdf.csv) |
| Table 2 and section S6 | [Other exposures](data/other-intervals.csv) | [Table 2](tables/table2.csv), [additional bank comparison](tables/appendix-S6-bank-25.csv) |

## Rebuild the pair data from public sources

The [source manifest](sources.csv) records 47 downloads, their observation dates, retrieval dates and SHA-256 digests. Original provider files are fetched to the local `raw/` directory and excluded from version control. The repository distributes derived results. Consult each provider's terms before redistributing its source materials.

For SEC requests, set `SEC_USER_AGENT` to your own name or organization and contact email, following [SEC fair access guidance](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data). On PowerShell use `$env:SEC_USER_AGENT="Your name your.contact@example.org"` with your details. On macOS or Linux use `export SEC_USER_AGENT="Your name your.contact@example.org"`.

```sh
python code/generate.py
python code/tables.py
python code/figures.py
```

The first command checks the download digests before replacing the derived CSVs. Run `python code/fetch.py` to verify the cache separately. A revised or unavailable provider file can prevent that step. The included CSVs remain sufficient for the offline workflow. [Data and methods](DATA.md) describes the samples, variable definitions and checks.

**ETF identifier scope.** The study describes matching by ISIN with CUSIP fallback. The public BlackRock CSV export used here omits both fields. This reconstruction uses the ticker and security name together and reproduces all 464 numerical entries in Tables S1–S6, excluding the threshold column. Matching table totals does not establish identity of the underlying security records.

## Citation and provenance

Use [CITATION.cff](CITATION.cff) for the release metadata. Version 1.0.0 corresponds to the manuscript's two figures, two main tables and six online tables. The code reconstructs the calculations from the documented sample definitions and public exports.
