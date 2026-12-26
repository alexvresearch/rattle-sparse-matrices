<p align="center"><img src="assets/one-hot.svg" width="88" alt=""></p>
<h1 align="center">Sparse matrices for Rattle</h1>
<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#one-hot-matrices">One-hot matrices</a> ·
  <a href="#compressed-sparse-rows">Compressed rows</a> ·
  <a href="#score-an-encoded-category">Learning</a> ·
  <a href="#verification">Verification</a> ·
  <a href="LICENSE">Apache 2.0</a>
</p>

Use `OneHot` to score categorical features with one index per observation.
Use `Csr` for weighted features, including observations with several active
columns or none. Both multiply a sparse matrix by a column of weights.
`Csr` also multiplies by the transpose, which lets a model turn prediction
errors into one gradient per feature.

## Quick start

From this checkout, run `./run` with Docker for x86-64 Linux and AVX2.
The [example](examples/quickstart.rt) scores four deliveries, then looks up
an event among a billion possible IDs.

```rust
use sparse::OneHot;

fn main() {
    // Delivery zones east, north and west have indices 0, 1 and 2.
    let zones = OneHot::new(3, vec![2, 0, 2, 1]).unwrap();
    let scores = zones.apply(&[-0.5, 0.25, 1.5]).unwrap();
    println!("Zone scores {:?}", scores);

    // Three events, one billion possible IDs. Inspect the last category.
    let ids = OneHot::new(1_000_000_000, vec![42, 999_999_999, 42]).unwrap();
    assert_eq!(ids.get(1, 999_999_999), Some(1.0));
    println!("{} rows, {} columns, {} stored indices", ids.rows(), ids.cols(), ids.indices().len());
}
```

```text
Zone scores [1.5, -0.5, 1.5, 0.25]
3 rows, 1000000000 columns, 3 stored indices
```

For a local Bazel consumer, place the checkout beside your project and add
these lines to `MODULE.bazel`. Depend on `@rattle_sparse_matrices//:sparse`.

```python
bazel_dep(name = "rattle_sparse_matrices")
local_path_override(module_name = "rattle_sparse_matrices", path = "../rattle-sparse-matrices")
```

## One-hot matrices

- `OneHot::new(cols, indices)` takes a vector of zero-based column indices.
  It returns `Error::Index` if any index is at least `cols`.
  An empty batch can have any width, including zero.
- `rows()`, `cols()` and `indices()` expose the shape and borrowed indices.
  `get(row, col)` returns `Some(1.0)` at the active column, `Some(0.0)` at
  other valid columns and `None` outside the matrix.
- `apply(&weights)` selects one weight per row in input order. It returns
  `Error::Shape` unless the slice has exactly `cols()` weights, even for
  an empty batch. Inactive weights never enter the calculation.

Construction and scoring take linear time in the row count. Neither allocates
a dense matrix. Scoring borrows the full weight vector and allocates the
result. Lookup takes constant time. This representation excludes all-zero
rows and rows with more than one active feature.

## Compressed sparse rows

On `main`, run the [order example](examples/csr.rt) with
`./run examples/csr.rt`. The first order has three apples and a loaf of
bread. The next is empty. Its two offsets are both 2, so it contributes
zero and the third order starts at entry 2.

```rust
use sparse::Csr;

fn main() {
    let orders = Csr::new(
        4,
        vec![0, 2, 2, 5],
        vec![0, 2, 0, 1, 3],
        vec![3.0, 1.0, 2.0, 4.0, 1.0],
    ).unwrap();
    let prices = [0.50, 0.75, 2.00, 1.25];
    assert_eq!(orders.apply(&prices).unwrap(), vec![3.5, 0.0, 5.25]);

    // Pack two copies of the first order and one of each remaining order.
    let units = orders.apply_transpose(&[2.0, 1.0, 1.0]).unwrap();
    assert_eq!(units, vec![8.0, 4.0, 2.0, 1.0]);
}
```

`Csr::new(cols, offsets, indices, values)` takes ownership of the arrays.
Each row `i` occupies `offsets[i]..offsets[i + 1]` in both `indices` and
`values`. The offsets start at zero, never decrease and end at the common
length of both arrays. Use `[0]` for a matrix with no rows. Column indices
must increase strictly within each row. A malformed layout, including a
duplicate column in one row, gives `Error::Shape`. Once the layout passes,
any index at least `cols` gives `Error::Index`.

Read the shape with `rows()` and `cols()`. Borrow the arrays with
`offsets()`, `indices()` and `values()`. Construction and `apply(&weights)`
take time proportional to rows plus stored entries. Neither needs a dense
matrix. A weight count different from `cols()` gives `Error::Shape`.

On `main`, `apply_transpose(&weights)` takes one weight per row and returns
one sum per column. The example uses it to count the units to pack across
all orders. It visits the stored entries in row order and updates their
columns directly. The work scales with rows plus columns plus stored
entries. The only extra array is the dense result. A wrong weight count
or a result of 2^60 or more columns gives `Error::Shape` before allocation.
That limit keeps the result under 2^63 bytes on x86-64. The machine still
needs enough memory for the result.

Both products start each sum at positive zero. `apply` follows the stored
column order within a row. `apply_transpose` visits rows from first to last
for each column. Each multiplication and the following addition round
separately in binary64. An explicit zero times NaN gives NaN while an
omitted entry contributes nothing. The arithmetic contracts leave NaN
payloads unspecified.

## Score an encoded category

On `main`, `Csr::from_optional(cols, &indices)` accepts a slice of
`Option<usize>`. Each `Some(col)` stores a one at that column. Each `None`
leaves a row empty, including adjacent and trailing unknowns. Construction
takes linear time in the input length and preserves the fitted width.
It returns `Error::Shape` if the offsets would require 2^60 or more slots.
Otherwise, any present index at least `cols` gives `Error::Index`.

The [learning example](examples/learning/main.rt) fits a vocabulary and
scores seven new labels. Strict encoding rejects an unfamiliar label.
To give unknown labels zero contribution, pass the encoder's optional
indices directly to `Csr`.

```rust
let indices = encoder.indices_or_zero(&labels);
let rows = Csr::from_optional(encoder.categories().len(), &indices).unwrap();
```

The example subtracts the targets from the predictions returned by
`apply`. It passes those residuals to `apply_transpose` to compute the
gradient of half the sum of squared errors. An unknown label has no fitted
column to update.

```sh
./examples/learning/run.sh ../rattle-machine-learning ../rattle-linear-algebra
```

```text
category contributions  [2.5, 7.0, 0.0, 0.0, 2.5, -3.0, 0.0]
updated weights         [-2.5, 1.5, 7.5]
```

Use a local [Machine Learning checkout](https://github.com/alexvresearch/rattle-machine-learning)
with `OneHotEncoder::indices_or_zero` and [Linear Algebra 0.2.1](https://github.com/alexvresearch/rattle-linear-algebra/tree/v0.2.1).
The example builds the compressed rows directly without allocating a dense
indicator matrix.

## Verification

Run `./run test` for the [runtime tests](tests) and `./run prove` for
the AnTT checks on `//:sparse`. The [contracts](src/lib.rt) cover index
validation, layout, shape, lookup, each selected weight, the arrays built
from optional indices, the operation order in both products and the
returned errors.
Storage and runtime bounds follow from the implementation and sit outside
the contracts.
The runner compiles examples and tests with `--unproved`.
`./run check` runs the tests, examples and proofs.

## Next steps

Support building compressed rows from unsorted feature pairs.
