# Roadmap

[scipy.sparse](https://docs.scipy.org/doc/scipy/reference/sparse.html) is the
reference for what a sparse library covers.

## Available today

| Area | Supported | Limits |
| --- | --- | --- |
| Storage | Compressed rows and columns of `f64` | Compressed columns are unreleased on `main`. Reuse columns for transpose block products. |
| Reading | Borrow a row by index, including stored zeros | Checked access with `get_row` is unreleased on `main` |
| Building | Triplets, CSR arrays, all cells, one-hot, diagonals | Signed 32-bit and 64-bit CSR import, unsigned 32-bit import, export and payload size are unreleased on `main`. |
| Incremental construction | Append sorted rows or collect unsorted triplet batches on `main` (unreleased) | Batches stay in memory until assembly. No disk spill. |
| Matrix Market | Read general and symmetric coordinate patterns on `main` (unreleased) | [Strict text layout](docs/README.md#read-matrix-market-patterns), read only |
| Diagonals | Square main diagonal, rectangular offset diagonals and [DIA import](docs/README.md#import-padded-diagonals) | Offset diagonals and full-width DIA import are unreleased on `main`. |
| Kronecker products | Build compressed rows directly under a payload limit | Unreleased on `main`. Both inputs and the result must fit in memory. |
| Row batches | [Score selected rows directly](docs/README.md#score-a-batch-of-rows) in the requested order | Single weight vector, unreleased on `main`. |
| Arithmetic | Sums, products, scaling, transposes, forward and transpose blocks | Transpose blocks are unreleased on `main`. One thread. |
| Selecting | Rows and columns in any order, column ranges, joining, triangles | `gather_cols` is unreleased on `main` |
| Machine Learning | [Grouped ridge example](examples/learning/README.md) with sparse rows and a fitted vocabulary | Unreleased on `main`. One target is reloaded in memory. |
| Direct solving | Elimination with row swaps, factors to use again | Columns stay in order, so factors can fill up |
| Solving in rounds | Conjugate gradients, BiCGSTAB, least squares | No preconditioner |

## Next

1. A column order that keeps the factors small.
2. Preconditioners, first the diagonal and then an incomplete factor.
3. GMRES, for matrices on which BiCGSTAB breaks down.
4. The largest and smallest eigenvalues and singular values.
5. Several right sides at once.
6. DIA export and block-row interchange.
7. Matrix Market numeric values, more input layouts and file export.
8. A comparison with SciPy's speed.
9. Train more linear models on sparse rows and test prediction after a process restart.
