"""Check exact finite bounds by enumeration, subset formulas and an independent LP."""

import itertools
from collections import defaultdict

import numpy as np
from bounds import bounds
from scipy.optimize import linprog


def vectors(n, total):
    if n == 1:
        yield (total,)
        return
    for i in range(total + 1):
        for tail in vectors(n - 1, total - i):
            yield (i,) + tail


def cases(n, T):
    groups = defaultdict(set)
    for x in vectors(n, T):
        for k in range(1, 1 + sum(a > 0 for a in x)):
            for S in itertools.combinations(range(n), k):
                cutoff = min(x[i] for i in S)
                if cutoff > 0 and all(i in S or x[i] <= cutoff for i in range(n)):
                    groups[tuple((i, x[i]) for i in S)].add(x)
    return groups


def by_subsets(w, v, n, T, ranked):
    """Compute the extrema of total variation from tight event bounds."""

    def event(report, A):
        lo = sum(x for i, x in report.items() if i in A)
        cap = min(report.values()) if ranked else T
        mass = T - sum(report.values())
        capacity = len(A - report.keys()) * cap
        outside = (n - len(report) - len(A - report.keys())) * cap
        return lo + max(0, mass - outside), lo + min(mass, capacity)

    tv_min = tv_max = 0
    for mask in range(1 << n):
        S = {i for i in range(n) if mask & (1 << i)}
        a, b = event(w, S)
        c, d = event(v, S)
        tv_min = max(tv_min, a - d)
        tv_max = max(tv_max, b - c)
    return (T - tv_max) * T, (T - tv_min) * T, T * T


def direct_max(w, v, n, T, ranked):
    """Maximize the overlap of two complete portfolios with fixed report entries."""
    A = np.zeros((2 * n, 3 * n))
    E = np.zeros((2, 3 * n))
    limits = []
    for j, r in enumerate([w, v]):
        cap = min(r.values()) if ranked else T
        for i in range(n):
            t = j * n + i
            limits.append((r[i], r[i]) if i in r else (0, cap))
            A[t, t] = -1
            A[t, 2 * n + i] = E[j, t] = 1
    opt = linprog(
        [0] * (2 * n) + [-1] * n,
        A_ub=A,
        b_ub=np.zeros(2 * n),
        A_eq=E,
        b_eq=[T, T],
        bounds=limits + [(0, T)] * n,
        method="highs",
    )
    assert opt.success
    return -opt.fun / T


def run():
    T = 6
    cases_seen = 0
    lp = 0
    for n in [1, 2, 3, 4]:
        grouped = cases(n, T)
        for a, b in itertools.product(grouped, repeat=2):
            x, y = dict(a), dict(b)
            sol = bounds(x, y, T, T, True, n)
            scores = [
                sum(min(i, j) for i, j in zip(u, v))
                for u, v in itertools.product(grouped[a], grouped[b])
            ]
            assert sol == (T * min(scores), T * max(scores), T * T)
            cases_seen += 1
            if n <= 3 or cases_seen % 101 == 0:
                for ranked in [True, False]:
                    l, h, den = bounds(x, y, T, T, ranked, n)
                    assert (l, h, den) == by_subsets(x, y, n, T, ranked)
                    if cases_seen % 47 == 0 or n == 1:
                        assert abs(direct_max(x, y, n, T, ranked) - h / den) < 1e-9
                        lp += 1
    for n, minimum in [(6, 5), (5, 30)]:
        x, y = {0: 40, 1: 30}, {2: 45, 3: 25}
        assert bounds(x, y, 100, 100, True, n) == (100 * minimum, 6000, 10000)
    print(f"Passed {cases_seen} finite report pairs, subset checks and {lp} LP checks.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for verification.")
    run()
