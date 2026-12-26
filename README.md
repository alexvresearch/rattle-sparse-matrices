<p align="center"><img src="assets/one-hot.svg" width="88" alt=""></p>
<h1 align="center">Sparse matrices for Rattle</h1>
<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#one-hot-matrices">One-hot matrices</a> ·
  <a href="#compressed-sparse-rows">Compressed rows</a> ·
  <a href="#multiply-several-columns">Block products</a> ·
  <a href="#assemble-unsorted-triples">Triples</a> ·
  <a href="#fit-a-linear-model">Least squares</a> ·
  <a href="#score-an-encoded-category">Learning</a> ·
  <a href="#verification">Verification</a> ·
  <a href="LICENSE">Apache 2.0</a>
</p>

Use `OneHot` to score categorical features with one index per observation.
Use `Csr` for weighted features, including observations with several active
columns or none. Both multiply a sparse matrix by a column of weights.
`Csr` also takes several columns of weights at once. Multiply by the
transpose to turn prediction errors into a gradient for each feature and
output. On `main`, `LeastSquares` uses both products to fit a linear model
directly on sparse rows. Use [row selection](#select-a-batch-of-rows) to
split those rows for cross-validation.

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

### Select a batch of rows

On `main`, `select_rows(&rows)` copies whole rows in the requested order.
Use zero-based row numbers. Repeating a row copies its entries again.
An empty row still has a position in the result. Selecting no rows keeps
the source width and returns offsets `[0]`.

```rust
// Invoice the same orders in delivery order. Order 1 is empty.
let route = orders.select_rows(&[2, 0, 1, 0]).unwrap();
assert_eq!(route.offsets(), &[0, 3, 5, 5, 7][..]);
assert_eq!(route.apply(&prices).unwrap(), vec![5.25, 3.5, 0., 3.5]);
```

Selection checks the offsets buffer first, then scans requests in order
before allocating. An out-of-range row gives `Error::Index`. An offsets
array or either entry array needing 2^60 or more slots gives
`Error::Shape`. Work and storage scale with the number of requests and
copied entries, independently of the feature width. Stored zeros and
column order are preserved.

## Multiply several columns

On `main`, give each item in the [order example](examples/csr.rt) a unit
price and a mass in grams. Run `./run examples/csr.rt` to compute both
totals, then split the packing list between two vans.

```rust
let goods = [0.50, 150., 0.75, 200., 2.00, 500., 1.25, 1000.];
let invoices = orders.apply_block(2, &goods).unwrap();
assert_eq!(invoices, vec![3.5, 950., 0., 0., 5.25, 2100.]);

// Van A takes two copies of order 0 and one of order 1. Van B takes order 2.
let copies = [2., 0., 1., 0., 0., 1.];
let loads = orders.apply_transpose_block(2, &copies).unwrap();
assert_eq!(loads, vec![6., 2., 0., 4., 2., 0., 0., 1.]);
```

Both methods borrow a flat slice and return a flat vector. In each block,
row `i` starts at `i * outputs`, so the two van counts for each item sit
side by side. For an `m × n` matrix, both methods preserve the `p` output
columns.

| Method | Input | Result |
| --- | --- | --- |
| `apply_block(p, &weights)` | n × p | m × p |
| `apply_transpose_block(p, &weights)` | m × p | n × p |

The input length must match exactly, even for an empty result. Zero
outputs require an empty input and return an empty vector. An empty
inner dimension gives a block of positive zeros. Both methods return
`Error::Shape` before allocation if either block would have 2^60 or more
elements, a size calculation overflows or the input length is wrong.

One pass over the stored entries updates all outputs in the same arithmetic
order as the vector methods above. Omitted entries skip every output.
For positive `p` and `k` stored entries, the work is proportional to
`m + k * p` plus the result length. The result is the only new array.

## Assemble unsorted triples

On `main`, use `Csr::from_triplets(rows, cols, &entries)` when observations
arrive out of order. Each entry gives a zero-based row, a zero-based column
and a binary64 value. The [checkout example](examples/triplets.rt) builds
the same orders as above from scans across several lanes.

```rust
let scans = [
    (2, 3, 1.), (0, 2, 1.), (2, 0, 2.), (0, 0, 1.),
    (2, 1, 4.), (0, 0, 2.),
];
let orders = Csr::from_triplets(3, 4, &scans).unwrap();
assert_eq!(orders.offsets(), &[0, 2, 2, 5][..]);
assert_eq!(orders.indices(), &[0, 2, 0, 1, 3][..]);
assert_eq!(orders.values(), &[3., 1., 2., 4., 1.][..]);
```

Run `./run examples/triplets.rt`. Two scans of apples for order 0 give
one stored quantity of three. Order 1 stays empty. Each row stores its
columns in increasing order. At each coordinate the first value starts
the sum. Each later value adds to it in input order with one binary64
rounding. Cancellation leaves an explicit zero. NaN payloads are unspecified.

The temporary table uses 24 bytes per row on x86-64. More than
384,307,168,202,282,325 rows gives `Error::Shape` before allocation.
Otherwise a row or column outside the declared shape gives `Error::Index`.
Storage scales with rows and distinct coordinates, independently of width.
Inserting a new largest column in its row takes amortized constant time.
Out-of-order entries can scan and shift earlier entries in that row.
A single long row in reverse order takes quadratic time.

## Fit a linear model

On `main`, train one or more outputs with `LeastSquares`. For example,
estimate the cost of two items from three purchases, then predict the cost
of a basket containing both items.

```rust
use sparse::{Csr, LeastSquares};

fn main() {
    let purchases = Csr::from_optional(2, &[Some(0), Some(1), Some(0)]).unwrap();
    let prices = LeastSquares::fit(&purchases, 1, &[3., 6., 5.], 0.5, 3).unwrap();
    assert_eq!(prices.weights(), &[4., 5.25][..]);

    let basket = Csr::from_triplets(1, 2, &[(0, 0, 2.), (0, 1, 1.)]).unwrap();
    assert_eq!(prices.predict(&basket).unwrap(), vec![13.25]);
}
```

`LeastSquares::fit(&x, outputs, &targets, rate, steps)` starts every weight
at zero and runs exactly `steps` full-batch updates. The objective is half
the sum of squared errors. Each step uses the block products above to compute

```text
residuals = X W − targets
W         = W − rate × Xᵀ residuals
```

There is no implicit intercept or division by the row count. Choose a
rate for the scale and frequency of your features. In the example the
first item occurs twice, so a rate of 0.5 gives its average price in one
step. The second item occurs once and moves halfway to 6 each step.
A large rate can increase the loss even while every number stays finite.

For `m` rows, `n` features and `p` outputs, use row-major targets of size
`m × p`. Read `inputs()` and `outputs()` for `n` and `p`, and borrow
`weights()` for the `n × p` coefficients. `predict(&x)` accepts any number
of rows with the same feature width and returns one row of `p` scores
per observation. An empty row always scores zero. The dense working storage
scales with `(m + n) × p`. Training builds neither a dense feature matrix
nor a matrix of pairwise feature products.

- `FitError::Shape` covers zero training dimensions, a target count mismatch,
  the block size limits above and a different feature width at prediction.
- `FitError::Options` covers zero steps and rates that are nonpositive or
  non-finite.
- `FitError::NonFinite` covers non-finite data, including targets on empty
  rows, or non-finite arithmetic during training or prediction.

## Score an encoded category

On `main`, `Csr::from_optional(cols, &indices)` accepts a slice of
`Option<usize>`. Each `Some(col)` stores a one at that column. Each `None`
leaves a row empty, including adjacent and trailing unknowns. Construction
takes linear time in the input length and preserves the fitted width.
It returns `Error::Shape` if the offsets would require 2^60 or more slots.
Otherwise, any present index at least `cols` gives `Error::Index`.

The [learning example](examples/learning/main.rt) adjusts shipping cost and
delivery time for seven deliveries. Strict encoding rejects an unfamiliar
zone. To give unknown labels zero contribution, pass the encoder's
optional indices directly to `Csr`.

```rust
let indices = encoder.indices_or_zero(&labels);
let rows = Csr::from_optional(encoder.categories().len(), &indices).unwrap();
```

The zone list comes from a rate card fixed before collecting the data.
The example uses Learning's `FoldPlan::grouped` to hold out each customer
in turn. Select both sides of a fold from the same sparse matrix.

```rust
let split = folds.fold(i).unwrap();
let train = rows.select_rows(split.train()).unwrap();
let test = rows.select_rows(split.test()).unwrap();
```

Gather target pairs in `split.train()` order, fit on those rows alone,
then write predictions back at `split.test()` indices. This gives one
held-out prediction per delivery. The example computes mean absolute
error separately for cost and days over all deliveries. If categories
come from the observed data, fit the encoder on each training split
and use it to encode that split's held-out labels.

Each fitted zone has two weights. Refit on all deliveries, then reuse
the vocabulary to score a fresh batch. An unknown zone gets zero adjustment
and contributes nothing to the gradient.

```rust
let model = LeastSquares::fit(&rows, 2, &targets, 0.5, 3).unwrap();
let next = encoder.indices_or_zero(&["west", "city", "south"]);
let batch = Csr::from_optional(encoder.categories().len(), &next).unwrap();
assert_eq!(model.predict(&batch).unwrap(), vec![7., 4.375, 0., 0., 1.5, -1.5]);
```

```sh
./examples/learning/run.sh ../rattle-machine-learning ../rattle-linear-algebra
```

```text
Held-out mean absolute error 3.41 cost, 2.27 days
north cost -1.75, days 2.625
south cost 1.5, days -1.5
west cost 7.0, days 4.375
```

Use a local [Machine Learning checkout](https://github.com/alexvresearch/rattle-machine-learning)
with `OneHotEncoder::indices_or_zero`, `FoldPlan::grouped` and
`mean_absolute_error`, plus [Linear Algebra 0.2.1](https://github.com/alexvresearch/rattle-linear-algebra/tree/v0.2.1).
The example builds the compressed rows directly without allocating a dense
indicator matrix.

## Verification

Run `./run test` for the [runtime tests](tests) and `./run prove` for
the AnTT checks on `//:sparse`. The [contracts](src/lib.rt) cover index
validation, layout, shape, lookup, each selected weight, the arrays built
from optional indices and unsorted triples, all three arrays after row
selection, the operation order in vector and block products and duplicate
sums, each training step, predictions and the returned errors. The training
contract describes the finite sequence of updates. Convergence depends on
the data and learning rate.
Storage and runtime bounds follow from the implementation and sit outside
the contracts.
The runner compiles examples and tests with `--unproved`.
`./run check` runs the tests, standalone examples and proofs. The Learning
example runs separately with the two checkouts above.
