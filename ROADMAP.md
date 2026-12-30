# Roadmap

[scipy.sparse](https://docs.scipy.org/doc/scipy/reference/sparse.html) is the
reference for what a sparse library covers.

## Available today

| Area | Supported | Limits |
| --- | --- | --- |
| Storage | Compressed rows and columns of `f64` | Reuse columns for transpose block products. |
| Reading | Borrow a row by index, including stored zeros | Use `get_row` for a checked index |
| Building | Triplets, CSR arrays, all cells, one-hot, diagonals | [COO and CSR](docs/README.md#row-column-and-value-arrays) with signed 32-bit and 64-bit or unsigned 32-bit indices. |
| Incremental construction | Append sorted rows or collect unsorted triplet batches | Batches stay in memory until assembly. No disk spill. |
| Editing | [Set and remove single cells](docs/README.md#change-single-cells) | One row's later entries move with each change |
| Matrix Market | Read general and symmetric coordinate files. [Values](docs/README.md#read-matrix-market-files) and [writing](docs/README.md#write-a-matrix-market-file) too | No complex, skew-symmetric or dense array files. Writes `real general` only |
| Diagonals | Square main diagonal, rectangular offset diagonals and [DIA import and export](docs/README.md#import-padded-diagonals) | Padded rows must be as long as the matrix is wide |
| Blocks | [BSR import and export](docs/README.md#read-and-write-small-blocks) | One block size for the whole matrix. Stored as single entries |
| Kronecker products | Build compressed rows directly under a payload limit | Both inputs and the result must fit in memory. |
| Row batches | [Score selected rows directly](docs/README.md#score-a-batch-of-rows) in the requested order | Single weight vector |
| Arithmetic | Sums, products, scaling, transposes, forward and transpose blocks | One thread |
| Selecting | Rows and columns in any order, column ranges, joining, triangles | Use `gather_cols` for columns in any order |
| Machine Learning | [Grouped ridge example](examples/learning/README.md) with sparse rows and a fitted vocabulary | One target is reloaded in memory. |
| Direct solving | Elimination with row swaps, factors to use again, [several right sides](docs/README.md#several-right-sides), and [a column order with a limit](docs/README.md#smaller-factors) | One right side at a time with a column order |
| Solving in rounds | Conjugate gradients, BiCGSTAB, GMRES, least squares, with [reports](docs/README.md#reports-that-check-the-answer) and [preconditioners](docs/README.md#fewer-rounds) | One right side at a time |
| Symmetric eigenpairs | [Bounded Lanczos](API.md#symmetric-eigenpairs), smallest and largest algebraic Ritz pairs with direct residuals | One start, no restarts or multiplicity guarantee |

## Next

1. Restarted and block methods for clustered eigenvalues, and the largest and smallest singular values.
2. More Matrix Market layouts.
3. A comparison with SciPy's speed.
4. Train more linear models on sparse rows and test prediction after a process restart.
