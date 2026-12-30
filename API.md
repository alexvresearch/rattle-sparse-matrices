# API reference

Import from `sparse`. Every number is an `f64`, rows and columns count from zero,
and full matrices are lists of cells, row after row. The [guide](docs/README.md)
helps to choose a solver.

## Build a matrix

| Call | Result |
| --- | --- |
| `Sparse::from_triplets(rows, cols, items)` | From `(row, column, value)` in any order. Values for the same cell are added in the order they come. |
| [`Sparse::from_market(bytes, extent, limit)`](docs/README.md#read-matrix-market-files) | Read a Matrix Market coordinate file with real, integer or pattern entries. Bound both dimensions with `extent` and the expanded triplet count with `limit`. |
| `Sparse::from_market_pattern(bytes, extent, limit)` | Read a [Matrix Market coordinate pattern](docs/README.md#read-matrix-market-patterns) from `&[u8]`. Bound both dimensions with `extent` and the expanded triplet count with `limit`. |
| `push_row(row, max_entries)` | [append sorted pairs](docs/README.md#append-sorted-rows) in place and return the new row index. The total stored count must fit the limit. An error leaves the matrix unchanged. |
| `Sparse::from_dense(rows, cols, cells)` | From every cell. Zeros aren't stored. |
| `Sparse::from_arrays(cols, offsets, columns, values)` | From the three arrays that other tools call CSR. |
| `Sparse::from_arrays_u32(cols, offsets, columns, values)` | Import [CSR](docs/README.md#import-compressed-rows) with `u32` offsets and column indices, `usize` width and `f64` values. Invalid layout returns `Error::Layout`. |
| `Sparse::from_arrays_i32(cols, offsets, columns, values)`, `Sparse::from_arrays_i64(…)` | Import [signed CSR indices](docs/README.md#import-compressed-rows) from two `i32` or two `i64` arrays. Negative indices and malformed layouts give `Error::Layout`. |
| [`Sparse::from_coo(rows, cols, row_indices, columns, values)`](docs/README.md#row-column-and-value-arrays) | From three arrays in any order. `from_coo_u32`, `from_coo_i32` and `from_coo_i64` take other indices. |
| `Sparse::new(cols, ends, entries)` | From where each row ends, and all `(column, value)` pairs. It takes both lists over. |
| `Sparse::one_hot(cols, indices)` | A one in each row that has a column. `None` gives an empty row. |
| [`a.kronecker(&b, limit)`](docs/README.md#build-a-grid-operator) | Multiply every stored pair into compressed rows within a byte limit. |
| [`Sparse::from_dia(rows, cols, offsets, cells, limit)`](docs/README.md#import-padded-diagonals) | Read full-width DIA rows. The limit counts both dimensions and all padded input cells. |
| [`Sparse::from_bsr(cols, high, wide, offsets, columns, values)`](docs/README.md#read-and-write-small-blocks) | Read blocks of `high` by `wide` cells. |
| [`Sparse::from_offset_diagonal(rows, cols, offset, values, limit)`](docs/README.md#build-an-offset-diagonal) | Store a complete diagonal within a byte limit. Positive offsets start above the main diagonal. |
| `Sparse::empty(rows, cols)`, `identity(size)`, `from_diagonal(values)` | No entries, ones on the diagonal, or these numbers there. |

## Build from batches

Import `sparse::TripletBuilder` for [unsorted chunks](docs/README.md#collect-unsorted-chunks).

| Call | Result |
| --- | --- |
| `TripletBuilder::new(rows, cols, limit)` | An empty builder with a fixed shape and a maximum total number of input triplets. |
| `push_chunk(items)` | Append a slice of `(row, column, value)` triples and return the new total. A count overflow or excess gives `Error::Shape` before any out-of-bounds coordinate gives `Error::Index`. Either error leaves the builder unchanged. |
| `len()` | Number of accepted triplets, including duplicates and zeros. |
| `items()` | The accepted triplets as they came, with every duplicate and zero. |
| `build()` | The `Sparse` matrix so far, as `finish()` makes it. The builder stays and takes more. |
| `finish()` | Consume the builder and return the `Sparse` matrix for the concatenated chunks, adding duplicate values in arrival order. |

`TripletBuilder::within(rows, cols, bytes)` takes a [budget in bytes](docs/README.md#sizes-in-bytes)
instead, and `limit()` gives the number of triplets that it allows.

## Change it

`m.edit()` gives [`RowLists`](docs/README.md#change-single-cells), and `RowLists::new(rows, cols)` starts
with empty rows.

| Call | Result |
| --- | --- |
| `set(i, j, value)` | Store a value in place of an earlier one. A cell outside the matrix gives `Error::Index`. |
| `remove(i, j)` | Take an entry out and return its value, or `None`. |
| `get(i, j)`, `get_row(i)` | A stored value, or the pairs of a row. |
| `rows()`, `cols()` | The shape. |
| `finish()` | The `Sparse` matrix of the rows as they are now. The lists can change further. |

## Read it

| Call | Result |
| --- | --- |
| `rows()`, `cols()`, `count()` | The size, and how many entries are stored. A stored zero counts. |
| `get(row, col)` | The cell, or `None` outside the matrix. |
| `get_row(i)` | Borrow the same pairs as `row(i)` in constant time. Returns `Some` with an empty slice for an empty row and `None` outside the matrix. |
| `row(i)` | The `(column, value)` pairs of a row, columns rising. **It panics if there is no such row**, like an index. |
| `entries()`, `ends()` | All pairs, and where each row ends in them. |
| `offsets()`, `columns()`, `values()` | The arrays that `from_arrays` takes. |
| `to_arrays_u32()` | Return `(offsets, columns, values)` as two `Vec<u32>` and a `Vec<f64>`. Returns `Error::Shape` if any offset or stored column exceeds `u32::MAX`. |
| [`to_coo_u32()`, `to_coo_i32()`, `to_coo_i64()`](docs/README.md#row-column-and-value-arrays) | Row, column and value of each entry. |
| [`to_arrays_i32()`, `to_arrays_i64()`](docs/README.md#row-column-and-value-arrays) | Offsets, columns and values with signed indices. |
| [`Sparse::csr_bytes(…)`, `coo_bytes(…)`, `triplet_bytes(…)`](docs/README.md#sizes-in-bytes) | The size of the arrays before you make them. |
| [`m.to_bsr(high, wide, limit)`](docs/README.md#read-and-write-small-blocks) | Offsets, block columns and the cells of every block with an entry. |
| [`m.to_dia(limit)`](docs/README.md#import-padded-diagonals) | Rising offsets and one padded row for every diagonal with an entry. |
| `Sparse::csr_u32_bytes(rows, count)` | Payload bytes for those arrays. Returns `Error::Shape` if the stored count exceeds `u32::MAX` or the byte count exceeds `usize::MAX`. |
| [`to_market()`](docs/README.md#write-a-matrix-market-file) | The bytes of a `real general` Matrix Market file. `from_market` reads a finite matrix back exactly. |
| `to_triplets()`, `to_dense()` | Every entry, or every cell. |
| `diagonal()` | The cells on the diagonal, zeros included. |
| `is_finite()` | Whether every stored entry is finite. Construction checks the final entries once, so this takes constant time. |

## Compressed columns

Import `sparse::Csc` for [column lookup](docs/README.md#read-compressed-columns).
Both conversions allocate new storage and preserve the shape and stored entries.

| Call | Result |
| --- | --- |
| `matrix.to_csc()` | Convert a `Sparse` matrix to compressed columns. |
| `Csc::from_arrays(rows, offsets, indices, values)` | Import `usize` offsets, `usize` row indices and `f64` values. Malformed input gives `Error::Layout`. |
| `rows()`, `cols()`, `count()` | The original shape and number of stored entries, including zeros. |
| `get_col(j)` | Borrow a slice of `(row, value)` pairs in constant time. An empty column gives an empty slice inside `Some`. An out-of-bounds index gives `None`. |
| `offsets()`, `row_indices()`, `values()` | Copies of the three arrays in column order. |
| `apply_transpose_block(block, cols, limit)` | Multiply the transpose by a row-major block using the stored columns. The limit counts output cells. |
| `to_csr()` | Convert a `Csc` matrix to `Sparse` for arithmetic and solving. |

## Calculate

| Call | Result |
| --- | --- |
| `apply(values)` | The matrix times a vector. |
| [`apply_rows(rows, values)`](docs/README.md#score-a-batch-of-rows) | Multiply just the requested rows by a vector, keeping their order and repetitions. |
| `apply_transpose(values)` | The transposed matrix times a vector. Either sign of zero skips a finite row. If any entry in the matrix is infinite or NaN, zero-weight rows are checked individually. |
| `apply_block(block, cols)` | The matrix times a full matrix with that many columns. |
| `apply_transpose_block(block, cols, limit)` | [multiply the transpose by a block](docs/README.md#fit-several-targets). Requires `rows() * cols` inputs. Returns `cols() * cols` output cells or `Error::Shape` on mismatched input, size overflow or excess output. |
| `multiply(other)` | The matrix times another. |
| `add(other)`, `subtract(other)` | A sum or difference. |
| `combine(by, other, also)` | `by` times this one plus `also` times the other. |
| `multiply_cells(other)` | Each cell times the same cell. |
| `scale(by)`, `scale_rows(weights)`, `scale_cols(weights)` | Each entry times a number, or its row's or column's weight. |
| `sum()`, `row_sums()`, `col_sums()` | Sums of the entries. |
| `norm()` | The root of the sum of the squares. Very large numbers overflow it. |

## Change the shape

| Call | Result |
| --- | --- |
| `transpose()` | Rows become columns. |
| `select_rows(rows)` | These rows in this order. A row can come more than once. |
| `select_cols(start, end)` | The columns from `start` up to `end`, which is left out. |
| `gather_cols(cols)` | Output column `j` copies column `cols[j]`, including stored zeros. Repeats are allowed. An empty list keeps all rows with zero columns. Any out-of-range index gives `Error::Index`, even with no rows. |
| `stack(other)`, `beside(other)` | The other matrix below this one, or to its right. |
| `lower()`, `upper()` | The entries on one side of the diagonal, with the diagonal. |
| `prune(least)` | Without entries that are at most `least` from zero. `prune(0.0)` drops stored zeros. |

## Solve

| Call | Result |
| --- | --- |
| `solve(right)` | The solution for a square matrix, by elimination. |
| `factor()` | The `Factors` of a square matrix. |
| `solve_lower(right)`, `solve_upper(right)` | The solution for one triangle. Entries on the other side are left out. |
| `conjugate_gradients(right, tolerance, rounds)` | An `Answer` for a symmetric matrix with positive eigenvalues. |
| `bicgstab(right, tolerance, rounds)` | An `Answer` for any square matrix. It can break down. |
| `least_squares(right, penalty, tolerance, rounds)` | An `Answer` for a matrix of any shape: the least sum of squared differences plus `penalty` times the squared values. |

`Sparse::solve`, `Factors::solve`, `solve_lower` and `solve_upper` return only
finite solutions. They report `NonFinite` if substitution produces an infinity
or NaN, including overflow from finite inputs. The triangular solvers check
the shape first, then report `Singular` for any zero on the diagonal. They
reject infinite and NaN diagonal entries even when division would give zero.
They ignore the opposite triangle, including any infinities and NaNs there.

### Several right sides

| Call | Result |
| --- | --- |
| `solve_upper_block(block, cols)`, `solve_lower_block(block, cols)` | One triangle, for each column of a block. |
| `Factors::solve_block(block, cols)` | The whole matrix, for each column of a block. |

The block and the result go row by row, with `cols` numbers in a row. Every column
is exactly what `solve_upper`, `solve_lower` or `Factors::solve` gives for it. The
error is a `BlockError`:

| Error | Reason |
| --- | --- |
| `Shape` | The matrix isn't square, or the block's length isn't its rows times `cols`. |
| `Column { col, error }` | The first column that fails, and the error a single solve gives. |

A block without columns gives an empty block, also when the matrix is singular.

### Factors

`solve(right)` solves for a right side. `size()` is the number of rows, and `count()`
is how many numbers the factors keep.

`factor()` checks the pivots as it goes. A nonfinite pivot gives `NonFinite`,
but a nonfinite entry above the diagonal can survive into the factors.
For example, the matrix with rows `[1, ∞]` and `[0, 1]` factors successfully.
Solving with right side `[1, 1]` then gives `NonFinite`. `Sparse::solve`
factors first, so a factorization error takes precedence over a wrong length
on the right.

### Factors in another column order

| Call | Result |
| --- | --- |
| `column_order()` | The columns in the order of a minimum degree elimination. It is proved that each is there once. |
| `factor_ordered(most)` | `OrderedFactors` in that order. If they are too large, in the order of the matrix. |
| `factor_in_order(order, most)` | `OrderedFactors` in your order. |
| `factor_within(most)` | `Factors`, the same as from `factor()`. |

`most` is how many numbers the factors may keep. The order puts next the first of the
columns whose rows have the fewest other columns between them. Rows with more than
about `16 + 10 × √columns` entries don't count. The same matrix always gives the same
order. The time to find it grows with the square of the number of columns.

`OrderedFactors` has `solve(right)`, `size()`, `count()` and `order()`. The solution is
in the order of the matrix. The error is a `FillError`:

| Error | Reason |
| --- | --- |
| `TooLarge` | The factors would keep more than `most` numbers. |
| `Failed(error)` | What `factor()` gives. `Layout` if `order` doesn't have every column once. |

### Solvers with a report

| Call | For |
| --- | --- |
| `conjugate_gradients_report(right, start, scaling, stopping)` | A symmetric matrix with positive eigenvalues. |
| `bicgstab_report(right, start, help, stopping)` | Any square matrix. It can break down. |
| `gmres(right, start, help, width, stopping)` | Any square matrix. It keeps up to `width` vectors, then starts again. |
| `least_squares_report(right, penalty, start, scaling, stopping)` | A matrix of any shape. The error is that of the gradient. |
| [`least_squares_around(right, penalty, center, start, scaling, stopping)`](docs/README.md#a-penalty-around-earlier-values) | The same, with the penalty on the distance from `center`. Here a `start` of `None` is the center. |

`start` is an `Option<&[f64]>`, and `None` stands for zeros. `help` is a
`Preconditioner`: `None`, `Scaling(&scaling)` or `Incomplete(&factors)`. For conjugate
gradients and least squares `scaling` is an `Option<&Scaling>`, and a factor that
isn't above zero gives `Error::Indefinite`.

| `Stopping` | Meaning |
| --- | --- |
| `relative` | The error may be this many times what it is for zeros. |
| `absolute` | Or this large, if that is more. |
| `rounds` | How many rounds it may take in all. |

| `Report` | Meaning |
| --- | --- |
| `values` | The best values. They are always finite. |
| `rounds` | How many rounds it took. |
| `residual` | The length of the error, computed from these values and the matrix. |
| `target` | How large it may be. |
| `reason` | Why it stopped. |

| `Reason` | Meaning |
| --- | --- |
| `Settled` | The error is at most the target. It is proved that no other reason is given then. |
| `Rounds` | There are no rounds left. |
| `Stalled` | More rounds don't make the error smaller. |
| `Breakdown` | The method can't go on from here. Another one may. |
| `Indefinite` | Conjugate gradients found a direction that a positive matrix can't have. |
| `NonFinite` | A number became infinite or NaN. The values are from before that. |

An infinite or NaN number in `right` or `start` gives `Error::NonFinite`. So do ones
that are so large that the first error doesn't fit.

### Symmetric eigenpairs

`matrix.lanczos(&start, ask)` returns `Result<Spectrum, Error>`. The matrix
must be real, finite, square and exactly symmetric. A stored zero can match a
missing entry. Pass a finite, nonzero starting vector with one cell per column.
For very small or very large entries, first divide by the largest absolute
entry. When every nonzero entry is subnormal, rounding the starting norm
can leave the first vector off unit length and distort the eigenvalue. Check the residual
against your tolerance.
For a worked example, run `./run examples/lanczos.rt` to find two slow modes
of a [chain with fixed ends](examples/lanczos.rt).

| `Lanczos` | Meaning |
| --- | --- |
| `count` | Requested number of pairs, from one through the matrix order. |
| `rounds` | Maximum basis size, also from one through the order. A smaller budget than `count` allows partial results. |
| `largest` | Use `true` for descending eigenvalues and `false` for ascending. The comparison uses signed values. |
| `tolerance` | Finite, nonnegative absolute tolerance for each residual. |

The method builds a single Krylov basis. At each step it subtracts the previous
and current directions, then makes two full modified Gram–Schmidt passes over
the basis. A remaining norm at most `1e-15` times the norm of the current
matrix product ends basis growth. The projection uses cyclic Jacobi rotations
with a limit of 64 sweeps. With order `n` and basis size `m`, expect storage
proportional to `n m + m²`. Choose a modest budget on large inputs.

`Spectrum.rounds` counts basis vectors. Each `Eigenpair` in `Spectrum.pairs`
gives the projected `value`, a normalized lifted `vector`, and the computed
`residual` from the original matrix, `‖A vector − value vector‖₂`. Convergence
is checked after projection. Inspect `Spectrum.reason` before using the pairs.

| Reason | Interpretation |
| --- | --- |
| `Settled` | All requested pairs are present and their residuals meet the tolerance. |
| `Rounds` | The budget ran out with too few pairs or a residual above tolerance. |
| `Stalled` | The recurrence exhausted a smaller subspace. Even a zero residual can belong to the wrong end of the full spectrum. |
| `Breakdown` | The projected solve failed. The pair list is empty. |

A single seed can miss an eigenspace, and a repeated eigenvalue can yield
only one direction. Try another seed or a larger budget when needed. Small
residuals alone do not certify global ordering or multiplicity.

`Error::Shape` covers a rectangular input or wrong start length.
`Error::Option` covers invalid settings and a zero start. A missing or unequal
mirror entry gives `Error::Indefinite`. Negative eigenvalues are allowed.
`Error::NonFinite` covers nonfinite input data, overflow during basis growth
or failure to normalize and check a lifted vector.

### Incomplete factors

| Call | Result |
| --- | --- |
| `Sparse::factor_incomplete()` | The `IncompleteFactors` of a square matrix: lower and upper factors in the cells that the matrix has. |
| `solve(right)` | The solution for the factors. It is only near the one for the matrix. |
| `size()`, `count()` | The number of rows, and how many numbers are kept: as many as the matrix has. |

No rows change places. A pivot that is missing or zero gives `Singular`, and a
number that is infinite or NaN gives `NonFinite`, for the first row that fails.

### Scaling

| Call | Result |
| --- | --- |
| `Sparse::diagonal_scaling()` | One divided by each value on the diagonal of a square matrix. |
| `Sparse::least_squares_scaling(penalty)` | One divided by each column's sum of squares plus the penalty. |
| `Scaling::new(weights)` | Your own factors. |
| `weights()`, `is_positive()` | The factors, and whether all of them are above zero. |

A factor is never zero, infinite or NaN. A diagonal value that is missing or zero
gives `Singular`. One that is infinite or NaN, or too small to divide by, gives
`NonFinite`.

### Answer

| Field | Meaning |
| --- | --- |
| `values` | The solution so far. |
| `rounds` | How many rounds it took. |
| `error` | The length of the residual, as the solver follows it. For least squares it is that of the gradient. |
| `settled` | Whether the error is as small as asked. **Look at it before you use the values.** |

The error is small enough when it is at most `tolerance` times what it was for
a solution of zeros.

## Check singular triplets

Use `a.bidiagonalize(start, steps, cutoff)` to build a small upper bidiagonal
projection of a rectangular matrix. Supply a nonzero right vector of length
`a.cols()`, a step count from one through the smaller dimension and a finite
nonnegative absolute cutoff. Each step uses a sparse product and, if the
left direction survives, a transpose product. Both directions undergo two
passes of reorthogonalization against their respective earlier columns.

For a result `b`, the projected matrix has `b.left.len()` rows and
`b.right.len()` columns. Set entry `(i, i)` to `b.diagonal[i]` and entry
`(i, i + 1)` to `b.superdiagonal[i]` wherever those coefficients exist.
Other entries are zero. The two bases store **columns**, one vector per entry.

| `b.stop` | Meaning | Projected shape |
| --- | --- | --- |
| `Steps` | Used the budget and retained the final right vector | k × (k + 1) |
| `LeftBreakdown` | Next left norm was at most the cutoff | k × (k + 1), possibly 0 × 1 |
| `RightBreakdown` | Next right norm was at most the cutoff | k × k |

Here k is the number of accepted diagonal entries. Skip the projected solve
when k is zero. A breakdown can reflect the start vector or cutoff and does
not determine the rank.

The [projected SVD example](examples/projected/README.md) uses Linear Algebra
on that small matrix. Pass the resulting `(value, left coefficients, right
coefficients)` tuples to `a.lift_singular_triplets(&b, candidates)` in
nonincreasing value order. Equal values are allowed. The coefficient lengths
must match the two basis counts. An empty list checks the basis dimensions
and returns no triplets. Only actual candidates trigger numerical checks.
To check vectors already in the original coordinates, use
`a.singular_triplet(value, left, right)`.

Both calls normalize the two directions independently and return each
proposed value σ with vectors u and v and the computed Euclidean norms
`left_residual = ‖Av − σu‖₂` and `right_residual = ‖Aᵀu − σv‖₂`. Compare
both against your tolerance. Even exact zero residuals can describe an
interior singular value when the start misses an extreme direction.
There is no smallest-mode selection or convergence certificate.

Dimension mismatches give `Shape`. Invalid step counts, cutoffs, singular
values (negative or nonfinite), and increasing values give `Option`.
Normalizing a zero vector gives `Singular`. Nonfinite vectors, matrix
entries or measured norms give `NonFinite`.

### Audit a full projected spectrum

Call `a.audit_spectrum(&b, candidates, tolerance, gap)` before using the
last candidate from a full projected solve. A successful result contains
the entire ordered batch with both residuals recomputed. Its last entry
has the smallest **supplied** value. The audit cannot determine exact
rank, infer a true smallest singular value or bound floating-point error.

Use absolute thresholds in the same units as the singular values. For
example, `tolerance = 1e-12` and `gap = 1e-6` require each residual norm
to be at most 1e-12, every value to exceed 1e-6 and every adjacent
difference to exceed 1e-6. Choose the gap for the scale and resolution
of the application. A gap below the uncertainty can miss a cluster.

Let k be the smaller matrix dimension. The first failing check returns a
`SpectrumIssue`.

| Issue | Condition |
| --- | --- |
| `Tolerance` | Nonfinite thresholds, negative tolerance, nonpositive gap or gap below twice the tolerance |
| `IncompleteBasis` | k is zero, left count differs from k or right count lies outside k through the column count |
| `IncompleteSpectrum` | Candidate count differs from k |
| `Basis` | An input basis fails the Gram check |
| `Lift(error)` | Lifting fails, for example `Shape` for missing coefficients or `Option` for increasing values |
| `Dependent` | Lifted directions fail the Gram check, including sign-reversed duplicates |
| `NearZero` | A candidate value is at or below the gap |
| `Cluster` | Adjacent values differ by at most the gap |
| `Residual` | Either residual exceeds the tolerance |

The last four checks run per candidate in order. The Gram check tests each
squared length against one and each distinct pair's dot product against zero,
with absolute tolerance 1e-10 on both sides. This pairwise work is intended
for small full projections. As with lifting, the audit uses the basis vectors
and coefficients. It does not inspect the diagonal arrays or trust the stopping
reason. [The fixtures](tests/spectrum.rt) include a truncated projection with
zero residuals, a wide matrix and a cluster exactly at the chosen gap.

## Errors

| Error | Reason |
| --- | --- |
| `Shape` | The sizes don't fit together, or a matrix would be too large. |
| `Index` | A row or column is outside the matrix. |
| `Layout` | The columns of a row don't rise, or the parts don't fit together. |
| `Singular` | A pivot is zero, so there isn't one solution. |
| `NonFinite` | A number on the way to the answer is infinite or NaN. |
| `Tiny` | The right side is so small that its squares vanish. Multiply it first. |
| `Indefinite` | Conjugate gradients found a direction that a positive matrix can't have. |
| `Option` | A tolerance or penalty is negative, infinite or NaN. |
