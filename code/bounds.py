"""Exact bounds for sparse reports. All input amounts are positive integers in fund-specific units."""

from itertools import product


def top(amounts, k):
    return dict(sorted(amounts.items(), key=lambda item: (-item[1], item[0]))[:k])


def bounds(w, v, total_w, total_v, ranked, catalog_size=None):
    """Return lower and upper numerators and common denominator for two partial reports."""
    assert w and v and min(w.values()) > 0 and min(v.values()) > 0
    T = total_w * total_v
    x = {i: a * total_v for i, a in w.items()}
    y = {i: b * total_w for i, b in v.items()}
    a, b = (min(x.values()), min(y.values())) if ranked else (T, T)
    r, s = T - sum(x.values()), T - sum(y.values())
    assert min(r, s) >= 0 and max(a, b) <= T
    known = sum(min(x[i], y[i]) for i in x.keys() & y.keys())
    left = sorted((x[i] for i in x.keys() - y.keys()), reverse=True)
    right = sorted(y[i] for i in y.keys() - x.keys())
    c = min(r, sum(min(a, q) for q in right))
    d = min(s, sum(min(b, q) for q in left))
    t = min(r - c, s - d)
    low = known
    if catalog_size is not None:
        m = catalog_size - len(x.keys() | y.keys())
        assert m >= 0 and r <= a * (len(right) + m) and s <= b * (len(left) + m)
        if ranked:
            assert t <= m * min(a, b)

            def fill(mass, cap, n):
                count, remainder = divmod(mass, cap)
                return ([cap] * count + [remainder] + [0] * n)[:n]

            u = left + fill(r, a, m + len(right))
            z = fill(s, b, m + len(left))[::-1] + right
            low += sum(min(i, j) for i, j in zip(u, z))
        elif m < 2:
            # A minimum occurs at a pair of vertices (one residual position per fund).
            u = left + [0] * (m + len(right))
            z = [0] * (len(left) + m) + right
            ix = range(len(left), len(u)) if r else [-1]
            iy = range(len(left) + m) if s else [-1]
            low += min(
                sum(min(q + r * (i == h), p + s * (j == h)) for h, (q, p) in enumerate(zip(u, z)))
                for i, j in product(ix, iy)
            )
        t = min(t, m * min(a, b))
    high = known + c + d + t
    assert 0 <= low <= high <= T
    return low, high, T


def decision(interval, percent):
    l, u, T = interval
    if u * 100 <= percent * T:
        return "within"
    if l * 100 > percent * T:
        return "above"
    return "unresolved"


def compare(a, b, k, catalog_size=None):
    A, B = sum(a.values()), sum(b.values())
    full = sum(min(a[i] * B, b[i] * A) for i in a.keys() & b.keys())
    x, y = top(a, k), top(b, k)
    base, rank = [bounds(x, y, A, B, use, catalog_size) for use in [False, True]]
    assert base[0] <= rank[0] <= full <= rank[1] <= base[1]
    return base, rank, full / (A * B)
