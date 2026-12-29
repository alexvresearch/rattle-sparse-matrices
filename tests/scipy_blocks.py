"""Compare the arrays that blocks.rt prints with SciPy's: ./run tests/blocks.rt | python tests/scipy_blocks.py"""
import json
import sys

import numpy as np
from scipy.sparse import coo_array

count = 0
for line in sys.stdin:
    parts = line.strip().split("|")
    if len(parts) != 7:
        continue
    rows, cols, high, wide = map(int, parts[0].split())
    dense, offsets, columns, values, diagonals, cells = (json.loads(part) for part in parts[1:])
    given = coo_array(np.array(dense, dtype=float).reshape(rows, cols))
    # A stored zero keeps its place, so compare patterns only where SciPy sees the same entries.
    blocks = given.tobsr((high, wide))
    blocks.sort_indices()
    if given.nnz:
        padded = given.todia()
        data = np.zeros((len(padded.offsets), cols))
        data[:, : padded.data.shape[1]] = padded.data
        ours = dict(zip(diagonals, np.array(cells, dtype=float).reshape(-1, cols).tolist()))
        for offset, band in zip(padded.offsets.tolist(), data.tolist()):
            assert ours.pop(offset) == band
        assert all(not any(band) for band in ours.values())
    ours = {}
    grid = np.array(values, dtype=float).reshape(-1, high, wide)
    for row in range(rows // high):
        assert columns[offsets[row]:offsets[row + 1]] == sorted(set(columns[offsets[row]:offsets[row + 1]]))
        for at in range(offsets[row], offsets[row + 1]):
            ours[row, columns[at]] = grid[at].tolist()
    for row in range(rows // high):
        for at in range(blocks.indptr[row], blocks.indptr[row + 1]):
            assert ours.pop((row, int(blocks.indices[at]))) == blocks.data[at].tolist()
    assert all(not np.any(block) for block in ours.values())
    count += 1
assert count == 60
print(count, "matrices match")
