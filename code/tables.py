"""Regenerate the main and online tables offline from pair-level data. No raw downloads."""

import csv
from collections import Counter
from statistics import median

from inputs import ROOT

DATA = ROOT / "data"
OUT = ROOT / "tables"
OUT.mkdir(exist_ok=True)
DECISIONS = ("within", "above", "unresolved")


def load(name):
    with (DATA / name).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def write(label, fields, rows):
    with (OUT / (label + ".csv")).open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(fields.split())
        w.writerows(rows)


def counts(rows, limit, lo, hi):
    # Allow tiny representation error in the rounded-weight LP solver.
    eps = 1e-9 if lo.startswith("rounded") else 0
    tally = Counter()
    for row in rows:
        l, u = float(row[lo]), float(row[hi])
        assert 0 <= l <= u + eps and u <= 1 + eps
        tally[
            "within"
            if u <= limit / 100 + eps
            else "above"
            if l > limit / 100 + eps
            else "unresolved"
        ] += 1
    return [tally[s] for s in DECISIONS]


def equity():
    intervals = load("etf-intervals.csv")
    depths = load("etf-depths-all.csv")
    plot = load("pair-depths.csv")
    assert len(plot) == 210 and len(intervals) == 840 and len(depths) == 1680
    assert all(
        float(x["lower"])
        <= float(x["full_overlap"])
        <= float(x["upper_used"])
        <= float(x["upper_ignored"])
        for x in intervals
    )
    expected = {}
    with (ROOT / "reference" / "appendix.csv").open(encoding="utf8") as f:
        for table, limit, *vals in list(csv.reader(f))[1:]:
            expected[table, int(limit)] = [float(v) for v in vals if v]
    actual = {}
    main = []
    cols = ["limit_pct"] + [
        f"{tag}{method}_{s}"
        for tag in ["exact_", "rounded_"]
        for method in ["ignored", "used"]
        for s in DECISIONS
    ]
    for number, k in enumerate([3, 5, 10, 20], 1):
        table = "S" + str(number)
        sample = [x for x in intervals if int(x["depth"]) == k]
        assert len({(r["fund_a"], r["fund_b"]) for r in sample}) == len(sample) == 210
        rows = []
        for tau in range(10, 81, 10):
            out = []
            for tag in ["", "rounded_"]:
                for mode in ["ignored", "used"]:
                    c = counts(sample, tau, tag + "lower", tag + "upper_" + mode)
                    out.extend(c)
                    if k == 10 and tau == 50:
                        main.append(
                            [
                                "rounded" if tag else "exact",
                                mode,
                                *c,
                                *[f"{v / 2.1:.1f}" for v in c],
                            ]
                        )
            actual[table, tau] = out
            rows.append([tau, *out])
        write(table, " ".join(cols), rows)
    write(
        "table1", "weights rank within above unresolved within_pct above_pct unresolved_pct", main
    )
    s5, s6 = [], []
    for tau in range(10, 81, 10):
        rows = [x for x in depths if int(x["limit_pct"]) == tau]
        assert len(rows) == 210
        base = [int(r["depth_rank_ignored"]) for r in rows]
        rank = [int(r["depth_rank_used"]) for r in rows]
        diff = [a - b for a, b in zip(base, rank)]
        assert min(diff) >= 0
        savings = [int(r["positions_saved"]) for r in rows]
        within = [i for i, x in enumerate(rows) if float(x["full_overlap"]) <= tau / 100]
        above = [i for i in range(210) if i not in within]
        assert all(diff[i] == 0 for i in above)
        a = [median(base), median(rank), median(diff), median(savings), sum(x > 0 for x in diff)]
        b = [
            len(within),
            median(base[i] for i in within),
            median(rank[i] for i in within),
            len(above),
            median(rank[i] for i in above),
        ]
        actual["S5", tau], actual["S6", tau] = a, b
        s5.append([tau, *a])
        s6.append([tau, *b])
        if tau == 50:
            for r, z in zip(rows, plot):
                assert all(r[c] == z[c] for c in r if c != "limit_pct")
            assert (sum(k <= 20 for k in rank), sum(k <= 20 for k in base)) == (143, 39)
            for r, z in zip([x for x in intervals if x["depth"] == "10"], plot):
                assert (r["fund_a"], r["fund_b"]) == (z["fund_a"], z["fund_b"])
                for key, label in (
                    ("lower", "lower_10"),
                    ("upper_used", "upper_10_rank_used"),
                    ("upper_ignored", "upper_10_rank_ignored"),
                ):
                    assert r[key] == z[label]
    write(
        "S5",
        "limit_pct median_ignored median_used median_depth_saved median_positions_saved improved_pairs",
        s5,
    )
    write(
        "S6",
        "limit_pct within median_ignored_within median_used_within above median_both_above",
        s6,
    )
    assert len(actual) == len(expected) == 48
    for key, reported in expected.items():
        assert actual[key] == reported, (key, actual[key], reported)
    print("Table 1 and S1-S6 reproduced. All 464 appendix values agree with the reported values.")


def other():
    results = []
    rows = load("other-intervals.csv")
    assert len(rows) == 1012
    assert (
        len({tuple(r[k] for k in ("sample", "as_of", "portfolio_a", "portfolio_b")) for r in rows})
        == 1012
    )
    for r in rows:
        assert (
            float(r["lower_ignored"])
            <= float(r["lower_used"])
            <= float(r["full_overlap"])
            <= float(r["upper_used"])
            <= float(r["upper_ignored"])
        )
    checks = {
        ("prime", 50): [3, 2, 121, 24, 2, 100],
        ("bank", 50): [119, 2, 749, 480, 2, 388],
        ("treasury", 50): [0, 0, 16, 0, 0, 16],
        ("treasury", 25): [0, 4, 12, 0, 4, 12],
        ("bank", 25): [21, 12, 837, 147, 12, 711],
    }
    for (sample, limit), expected in checks.items():
        subset = [row for row in rows if row["sample"] == sample]
        actual = [
            v
            for mode in ["ignored", "used"]
            for v in counts(subset, limit, "lower_" + mode, "upper_" + mode)
        ]
        assert actual == expected, (sample, limit, actual)
        results.append([sample, len(subset), subset[0]["depth"], limit, *actual])
    fields = "sample pairs depth limit_pct within_ignored above_ignored unresolved_ignored within_used above_used unresolved_used"
    write("table2", fields, results[:-1])
    write("appendix-S6-bank-25", fields, results[-1:])
    print("Table 2 and the additional 25% bank comparison in section S6 reproduced.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for verification.")
    equity()
    other()
