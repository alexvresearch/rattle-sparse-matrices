<p align="center"><img src="assets/one-hot.svg" width="88" alt=""></p>
<h1 align="center">Sparse matrices for Rattle</h1>
<p align="center">Matrices that are mostly zeros, and solvers for them.</p>
<p align="center">
  <a href="https://github.com/alexvresearch/rattle-sparse-matrices/releases/latest"><img src="https://img.shields.io/github/v/release/alexvresearch/rattle-sparse-matrices" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/alexvresearch/rattle-sparse-matrices" alt="Apache License 2.0"></a>
</p>
<p align="center">
  <strong><a href="#quick-start">Quick start</a></strong> ·
  <a href="docs/README.md">Guide</a> ·
  <a href="API.md">API reference</a> ·
  <a href="#benchmarks">Benchmarks</a> ·
  <a href="#contributing">Get help</a>
</p>

**rattle-sparse-matrices** stores only the cells that matter, in
[Rattle](https://github.com/anthropics/rattle).

- **Building** from triplets in any order, CSR arrays, full matrices or one-hot categories
- **Arithmetic**: sums, products, transposes, scaling, and sums of rows and columns
- **Selecting and joining** rows and columns, and changing single cells
- **Files and arrays**: Matrix Market, CSR, CSC, COO, BSR and DIA
- **Symmetric eigenpairs** with [bounded Lanczos and direct residual checks](API.md#symmetric-eigenpairs)
- **Direct solving** by elimination with row swaps, for one or many right sides, with
  a [column order](docs/README.md#smaller-factors) that keeps the factors smaller
- **Solving in rounds** with conjugate gradients, BiCGSTAB or GMRES, with
  [preconditioners](docs/README.md#fewer-rounds) and [reports](docs/README.md#reports-that-check-the-answer)
  that check the answer
- **Least squares** for any shape, with an optional penalty

Every function has a [proved contract](CONTRIBUTING.md#proof-coverage) that names
the exact floating-point operations and their order. The tests also compare 3,000
random matrices with the same work on every cell, and [400 more](tests/scipy_migration.py)
with SciPy.

[Version 0.4.0](CHANGELOG.md) includes the features marked as available on main.

## Quick start

You need Docker with Linux x86-64 and AVX2. On Apple silicon it runs under
translation. You can also [use a compiler that you built](docs/install.md#use-a-compiler-that-you-built).

```sh
git clone --branch v0.4.0 https://github.com/alexvresearch/rattle-sparse-matrices.git
cd rattle-sparse-matrices
./run
```

The [example](examples/quickstart.rt) finds the heat in a metal plate whose top
edge is kept at 100 degrees. That is 10,000 equations with 10,000 unknowns.

```rust
use sparse::Sparse;

fn main() {
    // Each of the 100 × 100 points settles at the average of its four neighbours.
    let side = 100usize;
    let mut items = Vec::new();
    let mut right = vec![0.0f64; side * side];
    for y in 0..side {
        for x in 0..side {
            let point = y * side + x;
            items.push((point, point, 4.0));
            if y > 0 { items.push((point, point - side, -1.0)); } else { right[point] = 100.0; }
            if y + 1 < side { items.push((point, point + side, -1.0)); }
            if x > 0 { items.push((point, point - 1, -1.0)); }
            if x + 1 < side { items.push((point, point + 1, -1.0)); }
        }
    }
    let plate = Sparse::from_triplets(side * side, side * side, &items).unwrap();
    println!("{} of {} cells stored", plate.count(), plate.rows() * plate.cols());

    let heat = plate.conjugate_gradients(&right, 1e-10, 1000).unwrap();
    assert!(heat.settled);
    println!("Settled after {} rounds", heat.rounds);
    for y in [0usize, 25, 50, 99] {
        println!("Row {:>2}, middle: {:.2} degrees", y, heat.values[y * side + 50]);
    }
}
```

```text
49600 of 100000000 cells stored
Settled after 310 rounds
Row  0, middle: 98.00 degrees
Row 25, middle: 52.92 degrees
Row 50, middle: 24.59 degrees
Row 99, middle: 0.34 degrees
```

[Add the library to a project](docs/install.md#import-the-bazel-library)

## Examples

| Program | What it shows |
| --- | --- |
| [factor.rt](examples/factor.rt) | One matrix taken apart once and solved for several orders |
| [returns.rt](examples/returns.rt) | Combine sales and returns from several batches and retry a corrected batch |
| [grid.rt](examples/grid.rt) | Combine horizontal and vertical differences into a five-point stencil |
| [dia.rt](examples/dia.rt) | Import a SciPy DIA difference operator and skip its padding |
| [differences.rt](examples/differences.rt) | Build a first difference operator and apply the path Laplacian |
| [gradients.rt](examples/gradients.rt) | Update two regression targets using the same compressed columns |
| [postings.rt](examples/postings.rt) | Find documents containing a term using compressed columns |
| [csr.rt](examples/csr.rt) | Round-trip unsigned 32-bit CSR arrays and score three records |
| [orders.rt](examples/orders.rt) | Count items in a single order and distinguish empty orders from unknown ones |
| [ordered.rt](examples/ordered.rt) | What another order of the columns does to the factors |
| [precondition.rt](examples/precondition.rt) | How many rounds BiCGSTAB and GMRES save with a preconditioner |
| [ranks.rt](examples/ranks.rt) | The pages of a site that people reach most, from its links |
| [learning](examples/learning/main.rt) | Delivery costs per zone, with [Machine Learning](https://github.com/alexvresearch/rattle-machine-learning)'s encoder and folds |
| [grouped ridge](examples/learning/grouped.rt) | Fit two targets, hold out whole shops and reload a fitted vocabulary and quantity model |

Run one with `./run examples/factor.rt`. For the two learning examples,
see the [checkout and run instructions](examples/learning/README.md).

## Benchmarks

[Building a catalog](benches/workload-triplets.md) from 2,359,296 triplets took
**61.25–69.89 ms**, down from 65.87–74.56 ms in the previous version.
The two twelve-round runs showed a 6.3–7.0% drop in median build time.

[Scoring 32,768 products](benches/workload-padding.md) on the existing matrix
took **13.65–13.88 ms** in Rattle and **15.99–16.38 ms** in SciPy CSR.
Those are medians from two seven-round runs. All scores matched exactly.
The first round benefits from a long run of zero weights at the end of
the vector.

The following earlier benchmarks compare sparse storage with dense NumPy.
Times are in milliseconds on one core.

| Task | Rattle | NumPy, all cells |
| --- | ---: | ---: |
| 2,000 × 2,000 with 1% stored, times a vector | 0.02 | 0.66 |
| The same matrix times itself | 9.2 | 570 |
| Solve for a plate of 45 × 45 points | 13 | 206 |
| 100,000 × 100,000 with a million entries, times a vector | 1.0 | needs 80 GB |

The dense comparisons use the best of several runs in Linux x86-64 Docker under Rosetta on an
Apple M4 Pro.
[How to run them](benches/README.md)

## Documentation

[Guide](docs/README.md) · [API reference](API.md) · [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md)

## Contributing

[Report a bug](https://github.com/alexvresearch/rattle-sparse-matrices/issues) or read the
[contribution guide](CONTRIBUTING.md) for local tests and proof checks.

## License

Copyright 2026 [alexvresearch](https://github.com/alexvresearch). Licensed under the
[Apache License 2.0](LICENSE).
