"""Reference implementation and full-vector comparison for catalog scoring."""
import re
from time import perf_counter_ns

import numpy as np

USERS, ITEMS, CLICKS = 98_304, 32_768, 24
SEEN = [17, 42, 305, 8129]


def describe():
    import scipy

    return {"peer": "SciPy CSR", "scipy": scipy.__version__, "numpy": np.__version__,
            "users": USERS, "items": ITEMS, "clicks_per_user": CLICKS,
            "rounds": 3, "restart": 0.2, "seen": SEEN, "dtype": "float64"}


def setup():
    pass  # Each implementation generates the same event stream in memory.


def histories():
    from scipy.sparse import csr_matrix

    event = np.arange(USERS * CLICKS, dtype=np.uint32)
    user = event // CLICKS
    x = (event + 1) * np.uint32(2654435761)
    y = (x ^ (x >> 16)) * np.uint32(2246822519)
    item = y >> 17
    col = np.where(event % CLICKS < 20, (user % 64) * 512 + item % 512, item)
    return csr_matrix((np.ones(event.size), (user, col)), shape=(USERS, ITEMS))


def recommend(graph, seed):
    users = np.asarray(graph.sum(axis=1)).ravel()
    items = np.asarray(graph.sum(axis=0)).ravel()
    users[users == 0] = 1
    items[items == 0] = 1
    scores = seed.copy()
    for _ in range(3):
        visits = graph @ (scores / items)
        scores = 0.8 * (graph.T @ (visits / users)) + 0.2 * seed
    scores[seed > 0] = 0.0
    return scores


def peer():
    graph = histories()
    seed = np.zeros(ITEMS)
    seed[SEEN] = 0.25
    if not 0 < recommend(graph, seed).sum() < 1:
        raise RuntimeError("Invalid warm-up score mass")
    start = perf_counter_ns()
    expected = recommend(graph, seed)
    return perf_counter_ns() - start, expected


def check(lines, expected):
    if len(lines) != ITEMS:
        raise ValueError(f"Expected {ITEMS} scores, got {len(lines)}")
    number = re.compile(r"[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")
    if not all(number.fullmatch(line) for line in lines):
        raise ValueError("Malformed catalog score")
    actual = np.array(lines, dtype=np.float64)
    if not np.isfinite(actual).all() or not np.isfinite(expected).all():
        raise ValueError("Non-finite catalog score")
    if (actual < 0).any() or actual[SEEN].any():
        raise ValueError("Negative score or unmasked seen item")
    error = np.abs(actual - expected)
    bad = np.flatnonzero(error > 1e-15 + 1e-12 * np.abs(expected))
    if bad.size:
        i = bad[0]
        raise ValueError(f"Item {i}: got {actual[i]}, expected {expected[i]}")
    return {"scores": ITEMS, "max_abs_error": float(error.max())}
