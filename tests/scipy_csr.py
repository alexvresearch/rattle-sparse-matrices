"""Reproduce the signed CSR fixtures in tests/operations.rt with SciPy."""
import numpy as np
from scipy.sparse import csr_array

for index in (np.int32, np.int64):
    rows = np.array([0, 0, 2], dtype=index)
    cols = np.array([3, 1, 0], dtype=index)
    matrix = csr_array((np.array([2.0, -0.0, -3.0]), (rows, cols)), shape=(3, 5))
    assert matrix.indices.dtype == matrix.indptr.dtype == index
    assert matrix.has_canonical_format
    assert matrix.indptr.tolist() == [0, 2, 2, 3]
    assert matrix.indices.tolist() == [1, 3, 0]
    assert matrix.data.tolist() == [-0.0, 2.0, -3.0]
    assert np.signbit(matrix.data[0])
    scores = matrix @ np.array([1.0, 3.0, 0.0, 4.0, 2.0])
    assert scores.tolist() == [8.0, 0.0, -3.0]
    print(matrix.indices.dtype, matrix.indptr, matrix.indices, matrix.data, scores)

    columns = matrix.tocsc()
    assert columns.shape == (3, 5)
    assert columns.has_canonical_format
    assert columns.indptr.tolist() == [0, 1, 2, 2, 3, 3]
    assert columns.indices.tolist() == [2, 0, 0]
    assert columns.data.tolist() == [-3.0, -0.0, 2.0]
    assert np.signbit(columns.data[1])
    restored = columns.tocsr()
    assert restored.indptr.tolist() == matrix.indptr.tolist()
    assert restored.indices.tolist() == matrix.indices.tolist()
    assert restored.data.tobytes() == matrix.data.tobytes()
    print("CSC", columns.indptr, columns.indices, columns.data)
