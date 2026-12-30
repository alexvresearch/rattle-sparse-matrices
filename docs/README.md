# Guide

[Installation](install.md) · [API reference](../API.md) · [Roadmap](../ROADMAP.md)

## Which cells are stored

A `Sparse` has a list of `(column, value)` pairs for each row. A cell without a
pair counts as zero, and takes no memory or time. A matrix with 100,000 rows and
columns and a million entries needs 17 MB instead of 80 GB.

A stored value can be zero too, for example when two triplets cancel. It takes
part in products, so a stored zero times infinity is NaN, while a missing cell
adds nothing. `prune(0.0)` drops stored zeros.

## Build from data

Triplets are the easiest way. They can come in any order, and values for the
same cell are added.

```rust
let sales = [(2, 3, 1.0), (0, 2, 1.0), (2, 0, 2.0), (0, 0, 1.0), (0, 0, 2.0)];
let orders = Sparse::from_triplets(3, 4, &sales).unwrap();
assert_eq!(orders.get(0, 0), Some(3.0));
```

A matrix can't be changed cell by cell. Collect the triplets first, or `add`
another matrix.

## Build a grid operator

`a.kronecker(&b, limit)` replaces each stored
entry in `a` with a scaled copy of `b`. For a grid with two rows and
three columns, the [grid example](../examples/grid.rt) repeats a three-point
operator along each row with `Sparse::identity(2).kronecker(&x, 272)`.
Adding `y.kronecker(&Sparse::identity(3), 240)` couples adjacent rows.
The [SciPy check](../tests/scipy_grid.py) applies the same stencil.

If `b` has `m` rows and `n` columns, stored entries `a[i,j]` and `b[k,l]`
produce a stored entry at `(i*m + k, j*n + l)`. Each row visits the stored
columns of `a` in order, then those of `b` in order within each block.
Absent entries produce no products. Explicit zeros participate in ordinary
`f64` multiplication, including the sign of zero and NaN for zero times
infinity. NaNs are canonicalized. No product is dropped.

The row count, column count and stored count are each the product of the
corresponding input counts. Even an empty result must have representable
dimensions. Before allocating, the method checks those counts and the
payload of `8 * rows + 16 * stored` bytes. Overflow or a payload above
`limit` or `i64::MAX` returns `Error::Shape`. Allow extra memory for the
inputs, allocator overhead and spare capacity. Each call has its own limit.

## Import padded diagonals

`Sparse::from_dia(rows, cols, offsets, cells, limit)`
accepts a SciPy DIA array with one full-width data row per signed `i64`
offset. Pass the offsets in their original order and flatten the data in
row-major order. For an array `a` in Python, check that
`a.data.shape == (len(a.offsets), a.shape[1])` before copying
`a.offsets.tolist()` and `a.data.ravel(order="C").tolist()`. Shorter or
longer data rows need to be adjusted to the full column count first.

For offset `d`, slot `j` goes to matrix row `j - d` and column `j`.
Slots outside the matrix are padding and their values are ignored. Every
slot inside the matrix is stored, including signed zeros. For example,
the [difference operator](../examples/dia.rt) uses these two padded rows
for a 4 by 5 matrix.

```rust
let data = [99., 1., 1., 1., 1., -1., -1., -1., -1., 99.];
let difference = Sparse::from_dia(4, 5, &[1, 0], &data, 19).unwrap();
```

Both 99s are padding. The [SciPy check](../tests/scipy_dia.py) uses the
same inputs. For a single unpadded diagonal, use `from_offset_diagonal`.

The limit counts `rows + cols + cells.len()`, including padding. The sum
must fit the limit and be below `2^57` to leave room for triplet storage
and vector growth. A size violation returns `Error::Shape`. This budget
counts elements. The triplet conversion also needs temporary arrays, so
allow extra memory. Duplicate checking compares each offset with the
remaining offsets and takes quadratic time in the number of bands.

A data length other than `cols * offsets.len()` or a duplicate offset
gives `Error::Layout`. Each offset must intersect the matrix or the call
returns `Error::Index`. Use empty offsets and data for an empty axis.

`m.to_dia(limit)` writes the arrays that `from_dia` reads. It keeps every
diagonal with a stored entry, with the offsets rising. The limit counts the cells,
`offsets.len() * cols`, so a matrix with entries all over needs a large one.

## Row, column and value arrays

`Sparse::from_coo(rows, cols, row_indices, columns, values)` reads three arrays
in any order, which other tools call COO. `from_coo_u32`, `from_coo_i32` and `from_coo_i64`
take narrower or signed indices. Values for the same cell are added in the order they come.
Arrays of different lengths give `Error::Layout`, and an index outside the matrix, such as a
negative one, gives `Error::Index`.

`to_coo_u32`, `to_coo_i32` and `to_coo_i64` write the arrays row after row, and
`to_arrays_i32` and `to_arrays_i64` write CSR. An index that doesn't fit gives `Error::Shape`.

```rust
let m = Sparse::from_coo_i32(3, 4, &[2, 0, 2], &[1, 3, 1], &[2.0, -3.0, 0.5]).unwrap();
assert_eq!(m.to_arrays_i64(), Ok((vec![0, 1, 1, 2], vec![3, 1], vec![-3.0, 2.5])));
```

### Sizes in bytes

| Call | Counts |
| --- | --- |
| `Sparse::csr_bytes(rows, count, index_bytes)` | The three CSR arrays with indices of 4 or 8 bytes |
| `Sparse::coo_bytes(count, index_bytes)` | The three COO arrays |
| `Sparse::triplet_bytes(rows, cols, count)` | The most that `from_triplets` and its input hold at once |

`TripletBuilder::within(rows, cols, bytes)` accepts as many triplets as such a budget allows,
and `limit()` says how many. The formulas are in [Arrays.antt](../specs/Arrays.antt). That
the buffers stay below them is worked out by hand and not proved.

## Change single cells

`RowLists` holds one list per row, so a cell can change without moving the rest
of the matrix. `m.edit()` copies a matrix into lists and `finish()` makes a matrix again.

```rust
let mut lists = Sparse::identity(3).edit();
lists.set(0, 2, 5.0).unwrap();
assert_eq!(lists.remove(1, 1), Some(1.0));
assert_eq!(lists.finish().to_triplets(), vec![(0, 0, 1.0), (0, 2, 5.0), (2, 2, 1.0)]);
```

`set` stores zeros too and gives `Error::Index` outside the matrix. A change looks for its
column by halves and moves the entries behind it in that row.
[Editing.antt](../proofs/Editing.antt) proves that every other cell keeps its value.

## Read and write small blocks

`Sparse::from_bsr(cols, high, wide, offsets, columns, values)` reads a matrix
of small dense blocks, each `high` rows by `wide` columns. These are the arrays
`indptr`, `indices` and `data.ravel()` of SciPy's `bsr_array`.

```rust
// Two rows of 2 by 2 blocks: one block at the left, then one at the right.
let m = Sparse::from_bsr(4, 2, 2, &[0, 1, 2], &[0, 1], &[1., 2., 3., 4., 5., 6., 7., 8.]).unwrap();
assert_eq!(m.row(3), &[(2, 7.), (3, 8.)]);
let (offsets, columns, values) = m.to_bsr(2, 2, 8).unwrap();
```

Every cell of a block is stored, zeros too. Blocks at the same place are added. Use
`prune` to drop zeros afterwards.

`m.to_bsr(high, wide, limit)` writes each block in which the matrix has an entry, with
zeros in its other cells. The limit counts the cells of all blocks. Its block columns rise.

| Error | Cause |
| --- | --- |
| `Shape` | A block side is zero or doesn't divide the matrix, or the blocks exceed the limit |
| `Layout` | The offsets don't start at zero or don't rise, or the arrays have the wrong lengths |
| `Index` | A block column lies outside the matrix |

[Blocking.antt](../proofs/Blocking.antt) proves which row and column each value of a block
goes to. [scipy_blocks.py](../tests/scipy_blocks.py) compares 60 matrices with SciPy.
Writing 200,000 blocks of 3 by 3 takes about 43 ms, and reading them 20 ms. SciPy takes
about 5 ms and 3 ms.

## Build an offset diagonal

Use
`Sparse::from_offset_diagonal(rows, cols, offset, values, limit)` to store
one diagonal, including any explicit zeros. A positive offset starts in
row zero at column `offset`. A negative offset starts in column zero at
row `|offset|`. Zero starts at the origin. For a square matrix with just
the main diagonal, you can still use `Sparse::from_diagonal(values)`.

From the starting cell `(r, c)`, supply exactly `min(rows - r, cols - c)`
values without padding. Each step moves down one row and right one column.
An offset outside the matrix or a length mismatch returns `Error::Shape`.
If either dimension is zero, only offset zero and an empty slice are valid.

The constructor checks the compressed payload of
`8 * rows + 16 * values.len()` bytes before allocating. Overflow or a size
above either `limit` or `i64::MAX` returns `Error::Shape`. The budget excludes
allocator overhead and spare capacity. Choose a limit that fits available memory.

The [finite differences example](../examples/differences.rt) adds diagonals
at offsets zero and one to subtract adjacent samples. Each 4 by 5 diagonal
needs 96 bytes. The [SciPy comparison](../tests/scipy_diagonals.py) checks
the same first differences and path Laplacian.

## Read Matrix Market files

`Sparse::from_market(bytes, extent, limit)` reads a
[Matrix Market](https://math.nist.gov/MatrixMarket/formats.html) coordinate
file, the format of the [SuiteSparse collection](https://sparse.tamu.edu).

```rust
let text = b"%%MatrixMarket matrix coordinate real symmetric\n3 3 4\n1 1 4\n2 1 -1\n3 2 -1.5\n3 3 4\n";
let matrix = Sparse::from_market(text, 3, 6).unwrap();
assert_eq!(matrix.values(), vec![4.0, -1.0, -1.0, -1.5, -1.5, 4.0]);
```

The banner must say `coordinate`, then `real`, `integer` or `pattern`, then
`general` or `symmetric`, in any case. Each value becomes the nearest `f64`,
so an integer above 2^53 may be rounded. A pattern entry counts as one.
Values for the same cell add up in file order.

Any number of spaces and tabs may separate the fields. Blank lines and
comment lines are allowed between records, and lines may end with CRLF. The last
line doesn't need a line feed. `inf` and `nan` are read as such. Check
`is_finite()` before solving with a file you don't trust.

`extent`, `limit` and the errors work as for patterns, described next.
Text that isn't a number gives `Error::Layout`.

## Write a Matrix Market file

`matrix.to_market()` gives the bytes of a `real general`
file with one line for each stored entry, row by row.

```rust
let file = matrix.to_market();
std::fs::write("matrix.mtx", &file).unwrap();
let back = Sparse::from_market(&file, matrix.rows().max(matrix.cols()), matrix.count()).unwrap();
```

Each value has the fewest digits that read back as the same `f64`, without an
exponent, so 1e300 takes 301 digits. Stored zeros and the sign of a zero are kept.
A symmetric matrix is written in full. `to_market` holds the file and a list of
all entries in memory at once. [Run an example](../examples/exchange.rt)

The proof covers the round trip. Reading the file of a finite matrix gives its
shape and exactly its entries, for every `extent` and `limit` with room for them.
Infinities are written as `inf` and any NaN as `NaN`, and the reader accepts both.

## Read Matrix Market patterns

`Sparse::from_market_pattern` reads the positions
of stored entries in a [Matrix Market](https://math.nist.gov/MatrixMarket/formats.html)
coordinate file. Each occurrence contributes one. Repeated coordinates
add up, so this document has two occurrences of the fourth term in row 3.

```rust
let text = b"%%MatrixMarket matrix coordinate pattern general\n% document terms\n3 5 4\n3 4\n1 2\n3 4\n1 4\n";
let matrix = Sparse::from_market_pattern(text, 5, 4).unwrap();
assert_eq!(matrix.values(), vec![1.0, 1.0, 2.0]);
```

Use the exact banner shown above or replace `general` with `symmetric`.
Optional comment lines start with `%` immediately after the banner.
Next come the row count, column count and record count, then one pair
of one-based coordinates per record. Use unsigned decimal digits,
one ASCII space between fields and a line feed after every line,
including the last. Blank lines, trailing spaces, tabs, CRLF, numeric
value fields and other banners are unsupported.

For symmetric input, supply a square matrix and only the lower triangle.
Off-diagonal coordinates produce two entries. Each diagonal produces one.

- `Error::Shape` means either dimension exceeds the second argument, the
  declared or expanded count exceeds the third, or a symmetric shape is
  rectangular. The entry limit counts duplicates before merging. It does
  not cover source bytes, spare capacity or CSR assembly workspace.
- `Error::Index` means a coordinate was zero or exceeded its dimension.
- `Error::Layout` covers unsupported input, numbers outside `usize`,
  records above the diagonal in symmetric mode and mismatched record counts.

See [the reader tests](../tests/market.rt) and [SciPy comparison](../tests/scipy_market.py).

## Collect unsorted chunks

Use `TripletBuilder::new(rows, cols, limit)` for
incoming batches that can update the same cells. Pass each batch to
`push_chunk` as a slice of `(row, column, value)` triples in any order.
It returns the number accepted so far. Use `len()` to check that count
between batches.

The limit counts **all input triplets** across accepted batches. Each
duplicate and each explicit zero uses one slot. An empty chunk uses none.
A chunk that would exceed the limit gives `Error::Shape`. Otherwise an
invalid coordinate gives `Error::Index`. Neither error accepts any part
of the chunk. The [sales and returns example](../examples/returns.rt)
corrects a store number and retries the entire batch.

`items()` shows the raw triplets, and `build()` gives the matrix so far while the
builder goes on. Repeated cells stay apart until then, as in SciPy's COO arrays.

Call `finish()` to consume the builder and create a `Sparse`. The result
matches a single `Sparse::from_triplets` call with all accepted chunks in
sequence. Duplicate sums follow that sequence even when rounding matters.
A zero sum still occupies a cell.

The builder keeps the raw triplets in memory until `finish()`. The limit
excludes spare vector capacity, the caller's buffers, assembly workspace
and the final matrix. If all triplets are already in one slice, use
`Sparse::from_triplets` directly to avoid copying them into a builder.

## Append sorted rows

Start with `Sparse::empty(0, cols)` or continue an
existing matrix. Call `push_row` with a slice of `(column, value)` pairs
and the maximum number of entries the whole matrix may store. It returns
the new row's zero-based index. An empty slice still adds a row. Each
explicit zero takes one entry.

The method first checks the resulting size. A count above the limit or
an overflowing size gives `Error::Shape`. An out-of-bounds, repeated or
decreasing column gives `Error::Layout`. Both failures leave all rows
intact, so the caller can correct the row or raise the limit and retry.
The limit covers stored pairs only. Row offsets and spare vector capacity
also use memory.

The [document search example](../examples/postings.rt) appends term counts
as documents arrive, then builds compressed columns once for lookup.

## Import compressed rows

For compressed sparse row (CSR) data, use `Sparse::from_arrays` with
`usize` offsets and column indices.
`Sparse::from_arrays_u32` accepts both arrays as `u32`. Pass the width as
a `usize` so that even column 4,294,967,295 can be addressed in a matrix
with 4,294,967,296 columns. Both constructors take `f64` values.

The offsets start at zero and never decrease. The last offset must equal
both the number of columns listed and the number of values. For `u32`
this limits the input to 4,294,967,295 stored entries. Columns must be in
bounds and strictly increasing within each row. A violation returns
`Error::Layout`. For unsorted data or duplicate entries use triplets.

In the [scoring example](../examples/csr.rt), offsets `[0, 2, 2, 3]` give
two entries in the first row, none in the second and one in the third.
The importer widens indices into the matrix's own storage. The
`offsets()` and `columns()` methods return `usize` arrays.

### From SciPy

Choose `Sparse::from_arrays_i32` for signed 32-bit
indices and `Sparse::from_arrays_i64` for signed 64-bit indices. For a
canonical SciPy CSR array `a`, pass `a.shape[1]` as the width, then
`a.indptr`, `a.indices` and `a.data` in that order. Both index arrays must
have the same signed type. Values must be `f64`.

Both methods reject negative offsets or columns, decreasing offsets and
mismatched counts with `Error::Layout` before allocating. They widen
validated indices to `usize` on the supported 64-bit target. The usual
column bounds and strict ordering checks still apply.

The [SciPy fixture](../tests/scipy_csr.py) builds a 3 × 5 array with an
empty row and a stored negative zero. Run `python3 tests/scipy_csr.py`
with NumPy and SciPy installed, then `./run tests/operations.rt` to check
the [same arrays and scores](../tests/operations.rt) in Rattle.

## Export compressed rows

`matrix.to_arrays_u32()` returns offsets, columns and values in
that order. Keep `matrix.cols()` alongside them to preserve trailing empty
columns. A wide matrix can still use this format if all stored column
numbers fit. Export checks every offset and stored column before allocating
the buffers. Any index above `u32::MAX` gives `Error::Shape`, even for a
stored zero.

To budget for the payload, call `Sparse::csr_u32_bytes(rows, count)` with
the number of rows and stored entries. Each of the `rows + 1` offsets
costs four bytes. Each entry adds four for the column and eight for the
value. The [example](../examples/csr.rt) exports three rows and three
entries in 52 bytes, then reloads the arrays and checks the scores.

The estimate excludes spare capacity and metadata. It rejects a count
above `u32::MAX` or a byte total above `usize::MAX` with `Error::Shape`.
Only export inspects the column numbers.

## Read one order

Use `get_row` when a customer supplies an order
number. It borrows the stored pairs in increasing column order without
copying them. For the orders above, order 1 exists but has no items.

```rust
assert_eq!(orders.get_row(0), Some(orders.row(0)));
assert!(orders.get_row(1).unwrap().is_empty());
assert_eq!(orders.get_row(3), None);
```

See [order totals](../examples/orders.rt) for a calculation that visits only
the stored products. If you already know the index is valid, `row(i)`
returns the slice directly.

## Select columns

`gather_cols` takes product numbers in report order.
For example, these totals show product 3 first, then product 0.

```rust
let report = orders.gather_cols(&[3, 0]).unwrap();
assert_eq!(report.col_sums(), vec![1.0, 5.0]);
```

Each requested column costs one binary search per row. A repeat copies the
same entries again. For a contiguous range use `select_cols(start, end)`.
For repeated lookups, build compressed columns once.

## Read compressed columns

Call `orders.to_csc()` to group each product's
orders together. The matrix keeps its original dimensions. A lookup with
`get_col(j)` borrows the stored entries for product `j` in increasing
order number. It returns `None` for an unknown product and an empty slice
inside `Some` for a known product with no orders.

The [document search example](../examples/postings.rt) uses the same idea
with documents as rows and terms as columns. It visits only the requested
term's entries and skips stored zeros.

To import CSC arrays directly, call
`Csc::from_arrays(rows, offsets, indices, values)`. Use one offset per
column plus the final entry count. Offsets start at zero and never
decrease. Row indices must be in bounds and strictly increasing within
each column. Duplicate or unsorted indices give `Error::Layout`. For
unsorted input use `Sparse::from_triplets` followed by `to_csc()`.

Call `to_csr()` to return to row storage for arithmetic. Each conversion
allocates space for the stored entries and the new offsets. Keep the same
`Csc` for all your column lookups.

## Score a batch of rows

Call `x.apply_rows(rows, weights)` to score a
sample of records. It gives the same result as selecting those rows
and calling `apply`. It allocates one score per request and reads the
stored entries of each requested row directly, including repeated rows.

```rust
let zones = Sparse::one_hot(3, &[Some(1), None, Some(0)]).unwrap();
let scores = zones.apply_rows(&[2, 1, 2, 0], &[3.5, 4.0, 7.0]).unwrap();
assert_eq!(scores, vec![3.5, 0.0, 3.5, 4.0]);
```

The missing category above has an empty row and scores zero. A stored
infinity times a zero weight gives NaN, just as in `apply`. Any invalid
index gives `Error::Index`. With valid indices, the weights must match
the matrix width even for an empty request, or you get `Error::Shape`.

The [delivery example](../examples/learning/main.rt) uses `select_rows`
for the training matrix reused by the solver and `apply_rows` for a
single pass over the held-out deliveries.

## Fit several targets

When the same features predict several targets, put the weights for each
feature next to one another. For a matrix `x` with one row per sample,
`x.apply_block(&weights, targets)` computes all predictions in sample
order. Subtract the observations to get the residuals.

Use
`x.apply_transpose_block(&residuals, targets, limit)` for the gradient
of half the sum of squared residuals. Each feature gets one output row
with one value per target. Each target uses the same product and sum
order as `apply_transpose`. Stored zeros participate, including when a
zero multiplies infinity.

The input must have `x.rows() * targets` values. The limit counts
`x.cols() * targets` output cells. A wrong length, size overflow or
excess output gives `Error::Shape`. With zero targets, pass an empty
slice and expect an empty result. The limit excludes temporary storage.

The `Sparse` method builds a temporary transpose for a nonempty target
set. For multiple updates, call `x.to_csc()` once and use the same
`apply_transpose_block` method on the resulting `Csc`. The
[two-target example](../examples/gradients.rt) does this for two
gradient steps. [SciPy](../tests/scipy_gradients.py) checks the same
weights independently.

## Choose a solver

| Your matrix | Use |
| --- | --- |
| Square, up to a few thousand rows | `solve`, or `factor` for several right sides |
| Large, symmetric, all eigenvalues positive | `conjugate_gradients` |
| Large and square, but not symmetric | `bicgstab` |
| More rows than columns, or the other way round | `least_squares` |
| Triangular | `solve_lower` or `solve_upper` |

`solve` gives an answer or an error. It fills in cells on the way, so a large
grid can need far more memory than the matrix. `Factors::count` tells how much.
A plate of 40 × 40 points has 7,840 entries, and its factors keep 126,478 numbers.
[Another order of the columns](#smaller-factors) can bring that down.

An almost singular matrix still gives an answer. It fits the equations, but a
small change of the right side can change it a lot.

### Several right sides

`Factors::solve_block`, `solve_upper_block` and `solve_lower_block` solve for all
columns of a block. The block goes row by row, like the one of `apply_block`, and
so does the result. Each column is bit for bit what a single solve gives.

```rust
let factors = matrix.factor().unwrap();
// Two right sides, (2, 4) and (4, 8), for a matrix of two rows.
match factors.solve_block(&[2.0, 4.0, 4.0, 8.0], 2) {
    Ok(block) => println!("{:?}", block),
    Err(BlockError::Shape) => println!("the block doesn't fit"),
    Err(BlockError::Column { col, error }) => println!("column {} fails with {:?}", col, error),
}
```

The error names the first column that fails. The factors stay usable after it.

### Smaller factors

How many numbers the factors keep depends on the order of the columns.
`factor_ordered` finds one that mostly gives smaller factors, and never keeps more
numbers than you allow:

```rust
match matrix.factor_ordered(10_000_000) {
    Ok(factors) => println!("{:?} with {} numbers", factors.solve(&right), factors.count()),
    Err(FillError::TooLarge) => println!("use a solver that works in rounds"),
    Err(FillError::Failed(error)) => println!("{:?}", error),
}
```

The solution is in the order of your matrix. If the factors are too large in the
new order, it tries the order of the matrix as well.

[This example](../examples/ordered.rt) takes a plate of heat apart in both ways:

| Points | Numbers kept | With an order | Time | With an order |
| ---: | ---: | ---: | ---: | ---: |
| 400 | 15,638 | 10,502 | 1.0 ms | 3.5 ms |
| 1,600 | 126,478 | 69,744 | 9.3 ms | 33 ms |
| 6,400 | 1,017,758 | 445,088 | 134 ms | 369 ms |

Finding the order takes longer than it saves here. It pays off when memory is short
or when you solve for many right sides. `column_order` gives you the order alone, and
`factor_in_order` takes any order you like, for example the one from an earlier
matrix with the same cells. An order can also make the factors larger, so compare
`count()`.

## Solvers that work in rounds

They only need products with the matrix, so the memory stays small. You choose
how exact the answer should be and how many rounds it may take.

```rust
let answer = matrix.conjugate_gradients(&right, 1e-10, 1000).unwrap();
if !answer.settled { println!("still {} off after {} rounds", answer.error, answer.rounds); }
```

If it doesn't settle, more rounds may help. If the rows have very different sizes,
bring them to the same size with `scale_rows`, and the right side with them. For
conjugate gradients scale rows and columns by the same weights, so that the matrix
stays symmetric. `bicgstab` can also break down, and then more rounds don't help. Use `solve`.

These solvers square the numbers on the right side. If they are smaller than about
`1e-100` or larger than `1e154`, you get `Error::Tiny` or `Error::NonFinite`. Multiply
the right side by a constant first, and divide the answer by it. `solve` has no such limit.

A tolerance under about `1e-14` asks for more than an `f64` can give.

### Reports that check the answer

`conjugate_gradients`, `bicgstab` and `least_squares` follow the error from round
to round, and rounding can make that drift from the real one. The solvers with a
report compute the error again from the values and the matrix before they stop:

```rust
let stopping = Stopping { relative: 1e-10, absolute: 0.0, rounds: 1000 };
let report = matrix.gmres(&right, None, Preconditioner::None, 30, stopping).unwrap();
println!("{:?}: {} off after {} rounds", report.reason, report.residual, report.rounds);
```

It is proved that the reason is `Settled` exactly when that error is at most the
target. If it is still too large, the solver goes on from the values it has. There
is no limit on how small or large the right side is. Pass `Some(&values)` instead
of `None` to start from values that you already have.

| Your matrix | Use |
| --- | --- |
| Symmetric, all eigenvalues positive | `conjugate_gradients_report` |
| Any square matrix | `bicgstab_report`, or `gmres` if that breaks down |
| Any shape | `least_squares_report` |

### A penalty around earlier values

`least_squares_report` keeps the values near zero, whatever `start` is. To keep them
near values that you already have, name those as the center:

```rust
let one = Sparse::identity(1);
let near_zero = one.least_squares_report(&[2.0], 1.0, Some(&[4.0]), None, stopping).unwrap();
let near_four = one.least_squares_around(&[2.0], 1.0, &[4.0], None, None, stopping).unwrap();
assert_eq!((near_zero.values[0], near_four.values[0]), (1.0, 3.0));
```

SciPy's `lsqr(a, b, damp=d, x0=x0)` is `least_squares_around(b, d * d, x0, …)`: it squares
`damp`, and `x0` is both the start and the center.

`gmres` keeps up to `width` vectors, 30 in the example. More of them need more
memory and mostly fewer rounds.

### Fewer rounds

Give a solver something that is near the inverse of the matrix. It then needs fewer
rounds for the same error:

```rust
let factors = matrix.factor_incomplete().unwrap();
let report = matrix.gmres(&right, None, Preconditioner::Incomplete(&factors), 30, stopping);
```

[This example](../examples/precondition.rt) solves for a plate of 60 × 60 points:

| Rounds | `bicgstab_report` | `gmres` |
| --- | ---: | ---: |
| Without help | 15 | 23 |
| With the diagonal | 8 | 16 |
| With incomplete factors | 3 | 6 |

A scaling helps when the rows have very different sizes. Conjugate gradients take
only a `Scaling`, since incomplete factors would spoil the symmetry it needs.

## Fit a line or a model

`least_squares` finds weights for the columns. Add a column of ones for a
constant term. A `penalty` above zero keeps the weights small, which is ridge
regression.

```rust
let weights = rows.least_squares(&targets, 0.1, 1e-10, 1000).unwrap().values;
let guesses = new_rows.apply(&weights).unwrap();
```

With `one_hot`, each category gets its own weight. The
[learning example](../examples/learning/main.rt) does this with an encoder.
