# Changelog

## Unreleased

- `least_squares_around` puts the penalty on the distance from values that you choose, as SciPy's
  `lsqr` does with `damp` and `x0`. `least_squares_report` keeps it on the distance from zero.
- `TripletBuilder` shows its raw triplets with `items()`, and `build()` makes the matrix so far without
  using the builder up.

## 0.3.0

- Take a matrix apart with its columns in [another order](docs/README.md#smaller-factors),
  so that the factors stay smaller, and set a limit for them. The order is proved to have
  each column once, and the solution to be in the order of the matrix.

- Solve with [a report](docs/README.md#reports-that-check-the-answer) that computes the
  error again from the answer. It is proved to say `Settled` exactly when that error is
  small enough. There is one for conjugate gradients, BiCGSTAB, least squares and
  `gmres`, which is new. They take a start and a
  [preconditioner](docs/README.md#fewer-rounds).

- Make [incomplete factors](API.md#incomplete-factors) with `factor_incomplete`. They
  are proved to keep exactly the cells of the matrix. Make a [scaling](API.md#scaling)
  from the diagonal or from the columns.

- Solve for [several right sides](docs/README.md#several-right-sides) with
  `Factors::solve_block`, `solve_upper_block` and `solve_lower_block`. Every column
  is proved to be what a single solve gives, and an error names the first column
  that fails.

- Read and write [row, column and value arrays](docs/README.md#row-column-and-value-arrays)
  with 32-bit and 64-bit indices, and write CSR with signed ones. Estimate the
  [size in bytes](docs/README.md#sizes-in-bytes) of either before making it.

- [Change single cells](docs/README.md#change-single-cells) with `RowLists`, and give a
  `TripletBuilder` a budget in bytes.

- Read and write [small dense blocks](docs/README.md#read-and-write-small-blocks)
  (BSR) with `from_bsr` and `to_bsr`, and write
  [diagonals](docs/README.md#import-padded-diagonals) with `to_dia`.

- Write [Matrix Market files](docs/README.md#write-a-matrix-market-file) with
  `to_market`. A finite matrix is proved to read back with the same shape,
  entries and bits.

- Read [Matrix Market files with values](docs/README.md#read-matrix-market-files)
  with `Sparse::from_market`. It takes real, integer and pattern entries, general
  or symmetric, and allows tabs, repeated spaces, blank lines and CRLF.

- Compare [400 random matrices](tests/scipy_migration.py) with SciPy, and prove a
  [separate project](tests/consumer) with the library's contracts.

## 0.2.0

- **Fixed.** Return `Error::NonFinite` when a direct, factored or triangular solve would
  give an infinity or NaN. Triangular solves also reject infinite diagonals.

- Import full-width DIA data with `Sparse::from_dia`. In-bounds zeros stay
  stored and values in padding are ignored.

- Score a list of rows with `apply_rows`. The delivery example uses this
  to predict held-out costs without copying the test rows.

- Run the [grouped ridge example](examples/learning/README.md) to score
  held-out shops and reload the quantity model with its training vocabulary.

- Use `a.kronecker(&b, limit)` to build a sparse Kronecker product within
  a byte limit. The grid example combines two such products.

- Build rectangular matrices with `Sparse::from_offset_diagonal`. The constructor
  checks the offset, exact value count and storage budget before allocating.

- Multiply a transpose by several vectors at once with
  `apply_transpose_block`. Set an output cell limit and reuse compressed
  columns for repeated gradient steps.

- Read general and symmetric Matrix Market coordinate patterns from bytes
  with `Sparse::from_market_pattern`. Set limits for the dimensions and the
  number of entries after symmetry expansion.

- Collect unsorted batches with `TripletBuilder` and a limit on total input
  triplets. Retry a rejected batch without duplicating its valid entries.
  Final assembly adds values in arrival order across batch boundaries.

- Append sorted rows to a `Sparse` matrix with `push_row`. Set a limit on
  total stored entries. A rejected row leaves the matrix unchanged.

- Borrow a column with `Csc::get_col`. Build compressed columns from CSC
  arrays or call `Sparse::to_csc`. Convert back with `Csc::to_csr`.

- Import CSR arrays with signed 32-bit or 64-bit offsets and columns using
  `Sparse::from_arrays_i32` and `Sparse::from_arrays_i64`. Both check for
  negative indices and malformed offsets before allocating matrix storage.

- Export unsigned 32-bit CSR buffers with `Sparse::to_arrays_u32` and
  estimate their payload with `Sparse::csr_u32_bytes`. Export rejects
  oversized offsets and columns before allocating the three buffers.

- Import CSR arrays with unsigned 32-bit offsets and columns using
  `Sparse::from_arrays_u32`. The matrix still uses native indices.

- Borrow the stored entries of a row with `Sparse::get_row`. An out-of-range
  index returns `None`. The existing `row` still requires a valid index.

- Skip trailing zero weights in `Sparse::apply` for finite matrices with
  enough entries per row. [Catalog scores](benches/workload-padding.md) include
  a comparison with the build before direct scatter.

- Build sparse matrices without two temporary triplet arrays. Transpose
  and triplet export each avoid a copy. The [catalog benchmark](benches/workload-triplets.md)
  separates construction, first use and repeated scoring.

- Check the final entries of each matrix once so that `is_finite()` takes
  constant time. [Transpose multiplication](benches/workload-finite.md)
  skips zero-weight rows of finite matrices without scanning their entries.

- Skip updating the output of [transpose multiplication](benches/workload-zero.md)
  for rows with a zero weight and finite entries. Infinities and NaNs still contribute.

- Process two stored entries per loop in sparse vector products and
  sums. The order of additions stays the same. See the
  [catalog scoring comparison](benches/workload-pairs.md).

- `Sparse::gather_cols` takes columns in any order, including repeats. It keeps
  stored zeros and needs no workspace proportional to the source width.

## 0.1.1

- Every function is now proved to end. The documentation of 0.1.0 already said
  so, but its proofs only covered panics. The code is the same.

## 0.1.0

The first release.

- One type, `Sparse`, with compressed rows of `f64`.
- Building from triplets, CSR arrays, all cells, one-hot categories and diagonals.
- Sums, products, transposes, scaling, selecting and joining.
- Elimination with row swaps, triangular solving, conjugate gradients, BiCGSTAB
  and least squares.
- Every function has a proved contract.

This replaces the earlier types on `main`. `Csr` and `OneHot` became `Sparse`, with
`from_arrays` for `Csr::new` and `one_hot` for the other. `LeastSquares::fit` took
fixed steps at a rate that you had to choose. `least_squares` finds its own steps
and says whether it settled.
