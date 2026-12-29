"""Check what migration.rt prints against SciPy and against plain Python.

./run tests/migration.rt | python3 tests/scipy_migration.py

The entries must be bit for bit what adding the triplets in their order gives.
SciPy must agree on the shape and the pattern, and on the values up to rounding,
since it may add in another order.
"""
import json
import struct
import sys
from io import BytesIO

import numpy as np
from scipy.io import mmread
from scipy.sparse import coo_array, csr_array


def floats(items):
    return np.array(items, dtype=np.uint64).view(np.float64)


def bits(value):
    return struct.unpack("<Q", struct.pack("<d", value))[0]


def near(theirs, ours, most):
    np.testing.assert_allclose(np.asarray(theirs).ravel(), floats(ours), rtol=0, atol=1e-13 * (1 + most))


def arrays_of(matrix):
    matrix = matrix.tocsr()
    matrix.sort_indices()
    return [list(matrix.shape), matrix.indptr.tolist(), matrix.indices.tolist(), matrix.data.view(np.uint64).tolist()]


cases = refused = arrays = 0
for line in sys.stdin:
    head, *parts = line.strip().split("|")
    parts = [json.loads(part) for part in parts]
    if head == "refused":
        try:
            mmread(BytesIO(bytes(parts[0])), spmatrix=False)
        except (ValueError, OverflowError):
            refused += 1
            continue
        raise AssertionError(bytes(parts[0]))
    if head == "arrays":
        offsets, columns, count = parts
        try:
            csr_array((np.ones(count), columns, offsets), shape=(len(offsets) - 1, 3)).check_format(full_check=True)
        except ValueError:
            arrays += 1
            continue
        raise AssertionError(parts)
    if len(parts) < 20:
        continue
    rows, cols = json.loads(head)
    (at_rows, at_cols, given, some_rows, some_cols, weights, others, block,
     shape, offsets, columns, values, col_offsets, row_indices, col_values) = parts[:15]
    picked_rows, picked_cols, square = parts[15:19], parts[19:23], parts[23:27]
    scores, some_scores, back, wide, sums = parts[27:]

    # Add the triplets one by one, in the order they came.
    folded = {}
    for i, j, value in zip(at_rows, at_cols, floats(given).tolist()):
        folded[i, j] = folded[i, j] + value if (i, j) in folded else value
    ours = {}
    for i in range(rows):
        for at in range(offsets[i], offsets[i + 1]):
            ours[i, columns[at]] = values[at]
    assert ours == {place: bits(value) for place, value in folded.items()}
    assert list(ours) == sorted(folded)

    theirs = coo_array((floats(given), (np.array(at_rows, int), np.array(at_cols, int))), shape=(rows, cols)).tocsr()
    theirs.sum_duplicates()
    assert arrays_of(theirs)[:3] == [shape, offsets, columns]
    near(theirs.data, values, abs(floats(given)).sum())

    # From here on both start with the same values.
    theirs = csr_array((floats(values), columns, offsets), shape=(rows, cols))
    turned = theirs.tocsc()
    assert turned.indptr.tolist() == col_offsets and turned.indices.tolist() == row_indices
    assert turned.data.view(np.uint64).tolist() == col_values
    assert arrays_of(theirs[np.array(some_rows, int), :]) == picked_rows
    assert arrays_of(theirs[:, np.array(some_cols, int)]) == picked_cols
    product = csr_array((floats(square[3]), square[2], square[1]), shape=square[0]).toarray()
    most = abs(theirs.data).sum()
    near((theirs @ theirs.T).toarray(), product.ravel().view(np.uint64), most * most)
    size = most * abs(floats(weights + others + block)).max(initial=0)
    near(theirs @ floats(weights), scores, size)
    near((theirs @ floats(weights))[np.array(some_rows, int)], some_scores, size)
    near(theirs.T @ floats(others), back, size)
    near(theirs @ floats(block).reshape(cols, 2), wide, size)
    near(theirs.sum(axis=0), sums, most)
    cases += 1
assert (cases, refused, arrays) == (400, 11, 5), (cases, refused, arrays)
print(cases, "matrices match,", refused + arrays, "bad inputs are refused by both")
