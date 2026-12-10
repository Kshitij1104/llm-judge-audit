"""Pure functions. Verdicts are 'small', 'large' or 'tie', never 'A'/'B'."""
from collections import Counter
from math import sqrt


def agreement(x, y):
    ids = x.keys() & y.keys()
    return sum(x[i] == y[i] for i in ids), len(ids)


def decided_agreement(x, y):
    """Agreement counted only on pairs where neither side said 'tie'."""
    ids = [i for i in x.keys() & y.keys() if x[i] != "tie" and y[i] != "tie"]
    return sum(x[i] == y[i] for i in ids), len(ids)


def cohen_kappa(x, y):
    """(observed - chance) / (1 - chance). O(n) time using hash-map counts."""
    ids = x.keys() & y.keys()
    n = len(ids)
    if not n:
        return None
    po = sum(x[i] == y[i] for i in ids) / n
    cx, cy = Counter(x[i] for i in ids), Counter(y[i] for i in ids)
    pe = sum(cx[k] * cy[k] for k in cx) / (n * n)
    return None if pe == 1 else (po - pe) / (1 - pe)


def wilson(k, n, z=1.96):
    """95% confidence interval for a proportion; behaves well for small n."""
    if not n:
        return (0.0, 0.0)
    p, d = k / n, 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, mid - half), min(1, mid + half))


def consensus(first, second):
    """A win counts only if it holds in both orders; otherwise tie."""
    return {i: first[i] if first[i] == second[i] else "tie"
            for i in first.keys() & second.keys()}


def moved_toward(before, after, target):
    score = lambda v: 1 if v == target else 0 if v == "tie" else -1
    return score(after) - score(before)
