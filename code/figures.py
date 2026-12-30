"""Draw the two manuscript figures from the checked 31 December 2025 pair data."""

import csv
from pathlib import Path
from statistics import median

import matplotlib as mpl

mpl.use("Agg")
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.ticker import NullLocator

base = Path(__file__).resolve().parents[1]
root = base / "figures"
root.mkdir(exist_ok=True)
with (base / "data" / "pair-depths.csv").open(encoding="utf8", newline="") as stream:
    pairs = list(csv.DictReader(stream))
n = len(pairs)
keys = [frozenset((p["fund_a"], p["fund_b"])) for p in pairs]
assert n == len(set(keys)) == 210 and len(set.union(*map(set, keys))) == 21
assert all(len(key) == 2 for key in keys)
ex = pairs[keys.index({"IJR", "IYW"})]
lo, high0, high = (
    100 * float(ex[c]) for c in ("lower_10", "upper_10_rank_ignored", "upper_10_rank_used")
)
assert lo == 0 and high0 == 100 and round(high, 2) == 40.89
used, ignored = [np.array([int(p["depth_rank_" + s]) for p in pairs]) for s in ["used", "ignored"]]
assert min(used) >= 1 and all(used <= ignored) and max(ignored) <= 400
assert (median(used), median(ignored), sum(used < ignored)) == (15, 77, 173)
assert all(float(p["full_overlap"]) <= 0.50 or k == k0 for p, k, k0 in zip(pairs, used, ignored))
k = np.arange(1, 401)
counts, counts0 = [np.searchsorted(np.sort(d), k, side="right") for d in (used, ignored)]
assert (counts[9], counts0[9], counts[19], counts0[19]) == (53, 0, 143, 39)
with (base / "tables" / "decision-cdf.csv").open("w", encoding="utf8", newline="") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(
        [
            "holdings_per_fund",
            "pairs_rank_used",
            "pairs_rank_ignored",
            "share_rank_used",
            "share_rank_ignored",
        ]
    )
    for x, a, b in zip(k, counts, counts0):
        writer.writerow([x, a, b, a / n, b / n])

ink, navy, teal, ochre = "#182734", "#2C405E", "#007C75", "#914A14"
light = "#DDE2E5"
mpl.rcParams.update(
    {
        "font.family": "STIXGeneral",
        "mathtext.fontset": "stix",
        "font.size": 11,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "axes.labelcolor": ink,
        "text.color": ink,
        "xtick.color": ink,
        "ytick.color": ink,
        "axes.edgecolor": ink,
        "axes.linewidth": 0.65,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.axisbelow": True,
    }
)


def save(fig, stem, title):
    fig.savefig(
        root / (stem + ".pdf"),
        metadata={"Title": title, "Author": "Nam Anh Le", "CreationDate": None},
    )
    fig.savefig(root / (stem + ".png"), dpi=300)
    plt.close(fig)


fig = plt.figure(figsize=(6.18, 1.58))
ax = fig.add_axes([0.166, 0.333, 0.655, 0.528])
ax.set(xlim=(0, 100), ylim=(-0.5, 1.5))
ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
ax.set_yticks([1, 0], ["Rank ignored", "Rank used"])
ax.spines["left"].set_visible(False)
ax.tick_params(axis="y", length=0, pad=9)
ax.tick_params(axis="x", length=3, pad=3)
ax.set_xlabel("Portfolio overlap", labelpad=3)
for row, upper, c, decision in [(1, high0, navy, "Unresolved"), (0, high, teal, "Within limit")]:
    ax.hlines(row, lo, upper, color=c, lw=3)
    ax.scatter([lo, upper], [row, row], s=32, c=c, clip_on=False, zorder=3)
    ax.text(104.5, row, decision, color=c, va="center", fontsize=10.8)
ax.annotate(
    f"{high:.2f}%",
    (high, 0),
    xytext=(0, 6),
    textcoords="offset points",
    ha="center",
    va="bottom",
    color=teal,
    fontsize=10.4,
)
ax.axvline(50, color=ochre, lw=1.25, ls=(0, (3, 2)), zorder=4)
ax.text(50, 1.60, "50% limit", ha="center", va="bottom", color=ochre)
save(fig, "Fig1-overlap", "How rank tightens overlap bounds for IYW and IJR")

fig = plt.figure(figsize=(6.18, 3.05))
ax = fig.add_axes([0.131, 0.183, 0.831, 0.768])
ax.set_xscale("log")
ax.set(xlim=(1, 400), ylim=(0, 102))
ticks = [1, 2, 5, 10, 20, 50, 100, 200, 400]
ax.set_xticks(ticks, list(map(str, ticks)))
ax.xaxis.set_minor_locator(NullLocator())
ax.set_yticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
ax.set_xlabel(r"Holdings disclosed per fund, $k$ (log scale)", labelpad=5)
ax.set_ylabel("Share of pairs decided", labelpad=5)
ax.grid(axis="y", color=light, lw=0.65)
ax.tick_params(length=3, pad=4)
ax.step(k, counts * 100 / n, where="post", color=teal, lw=1.85, label="Rank used")
ax.step(
    k,
    counts0 * 100 / n,
    where="post",
    color=navy,
    ls=(0, (4.2, 1.6)),
    lw=1.6,
    label="Rank ignored",
)
for depth, c in [(median(used), teal), (median(ignored), navy)]:
    ax.vlines(depth, 0, 50, ls=(0, (2, 2)), color=c, lw=0.85)
    ax.plot(depth, 50, "o", ms=5.4, mec="white", mew=0.65, color=c)
    ax.annotate(
        f"{depth:g}",
        (depth, 50),
        xytext=(-7, 3),
        textcoords="offset points",
        ha="right",
        va="bottom",
        color=c,
        fontweight="bold",
        fontsize=11.5,
    )
ax.legend(
    loc="upper left", frameon=False, handlelength=2.55, borderaxespad=0.55, handletextpad=0.7
)
save(fig, "Fig2-disclosure", "Information requirements across ETF pairs")
