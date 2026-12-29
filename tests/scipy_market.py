"""Read the same byte strings as market.rt and market_values.rt and check canonical CSR arrays."""
from io import BytesIO
from scipy.io import mmread


def check(source, shape, offsets, columns, values):
    matrix = mmread(BytesIO(source), spmatrix=False).tocsr()
    assert matrix.shape == shape
    assert matrix.indptr.tolist() == offsets
    assert matrix.indices.tolist() == columns
    assert matrix.data.tolist() == values
    print(matrix.shape, matrix.indptr, matrix.indices, matrix.data)


check(
    b"%%MatrixMarket matrix coordinate pattern general\n% document terms\n3 5 4\n3 4\n1 2\n3 4\n1 4\n",
    (3, 5), [0, 2, 2, 3], [1, 3, 3], [1.0, 1.0, 2.0],
)
check(
    b"%%MatrixMarket matrix coordinate pattern symmetric\n%\n% undirected graph\n4 4 3\n2 1\n3 3\n4 2\n",
    (4, 4), [0, 1, 3, 4, 5], [1, 0, 3, 2, 1], [1.0] * 5,
)
check(
    b"%%MatrixMarket matrix coordinate real general\n% flow\n\n 3  4 5\n1 1 2.5\n3 4 -1e-3\n1\t2  .5\r\n1 1 1.25E+1\n2 3 0\n",
    (3, 4), [0, 2, 3, 4], [0, 1, 2, 3], [15.0, 0.5, 0.0, -0.001],
)
check(
    b"%%MatrixMarket MATRIX Coordinate Real Symmetric\n3 3 4\n1 1 4\n2 1 -1\n3 2 -1.5\n3 3 4\n",
    (3, 3), [0, 2, 4, 6], [0, 1, 0, 2, 1, 2], [4.0, -1.0, -1.0, -1.5, -1.5, 4.0],
)
