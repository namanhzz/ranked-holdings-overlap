"""Exact disclosure depths and interval optimization for the 21 equity ETFs."""

import csv
from collections import defaultdict
from decimal import Decimal

import numpy as np
from scipy.optimize import linprog


def read(path):
    data = path.read_bytes()
    lines = data.decode("utf-8-sig").splitlines()
    assert "Dec 31, 2025" in lines[1]
    rows = csv.DictReader(lines[9:])
    acc = defaultdict(int)
    for row in rows:
        if row["Asset Class"] != "Equity":
            continue
        v = int(Decimal(row["Market Value"].replace(",", "")) * 100)
        if v > 0:
            acc[(row["Ticker"], row["Name"])] += v
    return sorted(acc.items(), key=lambda k: (-k[1], k[0])), sum(acc.values())


data = {}


def exact(i, j):
    A, Ta = data[i]
    B, Tb = data[j]
    total = Ta * Tb
    depth = {}
    npos = {}
    out = {}
    w = {}
    v = {}
    rw = rv = total
    for z in range(max(len(A), len(B))):
        if z < len(A):
            t, p = A[z]
            a = p * Tb
            w[t] = a
            rw -= a
        if z < len(B):
            t, p = B[z]
            b = p * Ta
            v[t] = b
            rv -= b
        K = sum(min(w[t], v[t]) for t in w.keys() & v.keys())
        onlyA = [w[t] for t in w.keys() - v.keys()]
        onlyB = [v[t] for t in v.keys() - w.keys()]
        c = min(rw, sum(min(a, p) for p in onlyB))
        d = min(rv, sum(min(b, p) for p in onlyA))
        u = K + min(rw + d, rv + c)
        u0 = K + min(rw + sum(onlyA), rv + sum(onlyB), rw + rv)
        assert 0 <= K <= u <= u0 <= total
        k = z + 1
        if k in [3, 5, 10, 20]:
            out[k] = (K / total, u0 / total, u / total)
        for t in range(1, 9):
            if t not in depth and (10 * K > t * total or 10 * u <= t * total):
                depth[t] = [k]
            if t in depth and len(depth[t]) == 1 and (10 * K > t * total or 10 * u0 <= t * total):
                depth[t].append(k)
        if k >= 20 and all(len(depth.get(t, [])) == 2 for t in range(1, 9)):
            break
    by_key = dict(B)
    full = sum(min(p * Tb, by_key.get(t, 0) * Ta) for t, p in A) / total
    assert all(L <= full <= U for L, U0, U in out.values())
    for t, (k, k0) in depth.items():
        npos[t] = sum(min(len(f), k0) - min(len(f), k) for f in [A, B])
    return out, depth, npos, full


def rounded(i, j, k, rank):
    # Units are 0.005 percentage points. For every reported holding
    # introduce an interval-constrained variable. Direct hypograph formulation.
    def reports(i):
        arr, T = data[i]
        return {t: 2 * ((v * 20000 + T) // (2 * T)) for t, v in arr[:k]}

    W, V = reports(i), reports(j)
    assert min([*W.values(), *V.values()]) >= 2
    I = sorted(W.keys() | V.keys())
    bounds = []
    c = []

    def var(bound, cost=0):
        bounds.append(bound)
        c.append(cost)
        return len(bounds) - 1

    x = {t: var((w - 1, w + 1)) for t, w in W.items()}
    y = {t: var((v - 1, v + 1)) for t, v in V.items()}
    z = {t: var((0, None), -1) for t in I}
    m = var((0, None), -1)
    a = var((0, 20000))
    b = var((0, 20000))
    rows = []
    rhs = []

    def add(plus, minus=None, right=0):
        row = np.zeros(len(bounds))
        row[plus] = 1
        if minus:
            row[minus] = -1
        rows.append(row)
        rhs.append(right)

    for Q, cap in [(x, a), (y, b)]:
        if rank:
            for vv in Q.values():
                add([cap], [vv])
        for t in I:
            add([z[t]], [Q.get(t, cap)])
        add([m] + list(Q.values()) + [z[t] for t in I if t not in Q], right=20000)
    sol = linprog(c, A_ub=rows, b_ub=rhs, bounds=bounds, method="highs")
    assert sol.success, sol.message
    return sum(min(W[t], V[t]) - 1 for t in W.keys() & V.keys()) / 20000, -sol.fun / 20000
