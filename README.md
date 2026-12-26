<p align="center"><img src="assets/one-hot.svg" width="88" alt=""></p>
<h1 align="center">Sparse matrices for Rattle</h1>
<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#one-hot-matrices">One-hot matrices</a> ·
  <a href="#score-an-encoded-category">Learning</a> ·
  <a href="#verification">Verification</a> ·
  <a href="LICENSE">Apache 2.0</a>
</p>

Score categorical features with one stored column index per observation.
`OneHot` represents a sparse matrix with exactly one unit entry per row.
It supports repeated categories and vocabularies too large to materialize.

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

## Score an encoded category

The [learning example](examples/learning/main.rt) fits an encoder,
looks up four labels in the fitted category order and scores them with
one stored index per row. Repeated labels select the same weight.
The contributions are `[2.5, 7.0, 2.5, -3.0]`.

```sh
./examples/learning/run.sh ../rattle-machine-learning ../rattle-linear-algebra
```

Use local checkouts of [Machine Learning](https://github.com/alexvresearch/rattle-machine-learning/tree/194196772609a13e3eb954e8fe88386dfec5dbc8)
and [Linear Algebra 0.2.1](https://github.com/alexvresearch/rattle-linear-algebra/tree/v0.2.1).
All labels in this example were seen during training. Decide how to
handle unknown labels before constructing the matrix. The index lookup
here scans the vocabulary.

## Verification

Run `./run test` for the [runtime tests](tests) and `./run prove` for
the AnTT checks on `//:sparse`. The [contracts](src/lib.rt) cover index
validation, shape, lookup, each selected weight and the errors.
Storage and runtime bounds follow from the implementation and sit outside
the contracts.
The runner compiles examples and tests with `--unproved`.
`./run check` runs the tests, examples and proofs.

## Next steps

Build row indices directly from a fitted vocabulary, including an explicit rule for unseen labels. Extend storage to multiple entries per row for mixed features.
