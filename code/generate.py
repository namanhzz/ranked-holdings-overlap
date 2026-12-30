"""Build the four pair-level CSVs using complete holdings in raw/."""

import csv
from itertools import combinations

import equity
import inputs
from bounds import compare
from fetch import fetch
from inputs import RAW, ROOT

DATA = ROOT / "data"


def save(name, header, rows):
    with (DATA / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)
    print(name, len(rows), "rows")


def equities():
    with (ROOT / "sources.csv").open(encoding="utf8") as stream:
        tickers = [r["file"][:-4] for r in csv.DictReader(stream) if r["provider"] == "BlackRock"]
    for i in tickers:
        equity.data[i] = equity.read(RAW / (i + ".csv"))
    assert len(equity.data) == 21
    assert sum(len(a) for a, T in equity.data.values()) == 6934
    assert len({label for a, T in equity.data.values() for label, v in a}) == 2526
    reports, distribution, plot = [], [], []
    for i, j in sorted(combinations(tickers, 2)):
        e, d, s, f = equity.exact(i, j)
        for k in (3, 5, 10, 20):
            low, high0, high = e[k]
            rlow, rhigh = equity.rounded(i, j, k, True)
            rlow0, rhigh0 = equity.rounded(i, j, k, False)
            assert abs(rlow - rlow0) < 1e-9 and rlow <= low + 1e-9 and low <= f <= high <= high0
            assert high <= rhigh + 1e-9 and high0 <= rhigh0 + 1e-9 and rhigh <= rhigh0 + 1e-9
            reports.append([i, j, k, f, low, high0, high, rlow, rhigh0, rhigh])
        for t in range(1, 9):
            k, k0 = d[t]
            assert k <= k0 and (f <= t / 10 or k == k0)
            distribution.append([i, j, 10 * t, k, k0, s[t], f])
        plot.append([i, j, *d[5], s[5], f, *e[10]])
    save(
        "etf-intervals.csv",
        "fund_a fund_b depth full_overlap lower upper_ignored upper_used "
        "rounded_lower rounded_upper_ignored rounded_upper_used",
        reports,
    )
    save(
        "etf-depths-all.csv",
        "fund_a fund_b limit_pct depth_rank_used depth_rank_ignored positions_saved full_overlap",
        distribution,
    )
    save(
        "pair-depths.csv",
        "fund_a fund_b depth_rank_used depth_rank_ignored positions_saved "
        "full_overlap lower_10 upper_10_rank_ignored upper_10_rank_used",
        plot,
    )


def other():
    rows = []

    def record(sample, date, name1, name2, x, y, k, m=None):
        base, rank, f = compare(x, y, k, m)
        pts = [num / interval[-1] for interval in (base, rank) for num in interval[:2]]
        rows.append([sample, date, name1, name2, k, m, len(x), len(y), f, *pts])

    for y in (2024, 2025):
        for sample, source, k, day in (
            ("bank", inputs.banks, 5, "06-30"),
            ("prime", inputs.prime, 10, "12-31"),
        ):
            pool = source(y)
            for a, b in combinations(sorted(pool), 2):
                record(sample, f"{y}-{day}", a, b, pool[a], pool[b], k)
    for dt in inputs.DATES:
        for group, x, y, m in inputs.treasury(dt):
            record("treasury", dt, "SOMA " + group, "Outside SOMA " + group, x, y, 20, m)
    save(
        "other-intervals.csv",
        "sample as_of portfolio_a portfolio_b depth catalog_size "
        "positions_a positions_b full_overlap lower_ignored upper_ignored lower_used upper_used",
        rows,
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O so all input and result checks stay active.")
    fetch()
    DATA.mkdir(exist_ok=True)
    equities()
    other()
