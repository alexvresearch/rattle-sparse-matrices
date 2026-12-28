# Personalized catalog scoring

[Latest comparison · Scoring products with zero-padded weights](workload-padding.md)

[Previous comparison · Building a sparse catalog from triplets](workload-triplets.md)

[Previous comparison · Checking stored values once per matrix](workload-finite.md)

[Previous comparison · Skipping finite rows with zero weight](workload-zero.md)

[Previous comparison · Walking sparse rows in pairs](workload-pairs.md)

A shopper has viewed items 17, 42, 305 and 8129. Which other products are
likely to interest them? This benchmark scores every item from the histories of
other shoppers. The fixture is synthetic and measures the cost of computing the scores. Recommendation quality requires separate evaluation.

The sparse matrix has 98,304 shoppers and 32,768 items in 64 departments.
Each shopper makes 20 clicks in one department and four across the catalog.
Both implementations mix the same event numbers using wrapping 32-bit
arithmetic and count repeat clicks in the same cell. They build the matrix
from 2,359,296 events before timing. Neither expands it into a dense table.

## One request

Start with equal probability on the four viewed items. Compute the total
clicks per shopper and per item. Run three rounds of the following walk.

1. Divide item scores by item totals and multiply by the click matrix to
   distribute probability to shoppers.
2. Divide shopper probabilities by shopper totals and multiply by the
   transposed matrix to return to items.
3. Keep 80% of the new probability and restart the other 20% on the original
   four items.

Zero totals act as divisors of one. Finally set viewed items to zero without
renormalizing. The output is a vector of dimensionless scores in catalog order.
The timer measures nanoseconds from computing totals through materializing all
masked scores. Each process first runs the same request once to warm up.
Graph construction, seed preparation, printing and validation are excluded.
The request assumes a graph whose totals have yet to be computed. It excludes
sorting, serving and any reuse of cached totals across shoppers.

## Comparison

[Rattle](workload.rt) uses row and column sums, `apply` and `apply_transpose`.
[SciPy](workload.py) uses `csr_matrix` sums, `@` and `.T @` with NumPy vectors.
CSR keeps the same sparse row access pattern and allows transpose products
without forming an item-by-item similarity matrix. Both use float64 with
each library's native index layout.

The checker compares all 32,768 scores. Each must be finite and nonnegative,
and viewed items must be exactly zero. Absolute error may be at most
`1e-15 + 1e-12 * abs(reference)` to allow different floating-point summation
orders over hundreds of interactions, with a small floor near zero.

## Local measurements

| Implementation | Median (ms) | Min–max (ms) |
| --- | ---: | ---: |
| Rattle | 18.303 | 17.739–18.875 |
| SciPy 1.18.1 CSR | 16.390 | 15.704–18.354 |

All 32,768 scores matched. The input graph was already built when the clock started. The sample ranges overlap, so the ordering is inconclusive.

[All seven pairs and source hashes](workload.json) · [Rattle program](workload.rt) · [Reference and checks](workload.py) · [Timing driver](measure.py)

Measured on 27 December 2026 using [library revision 69967f7](https://github.com/alexvresearch/rattle-sparse-matrices/tree/69967f7d979d16eaf4c9bc2fc94108af77d76e71).
An Apple M4 Pro ran Linux x86-64 containers under translation in an eight-vCPU
ARM Linux VM. These timings describe this workload and environment. Native
hardware, other inputs and different compiler settings can change the result.

The driver checks a preliminary pair and rejects missing, extra and malformed
output. It then runs seven pairs in fresh processes with one warm-up per side,
alternating which side goes first. Every pair must pass the output checks.
The library proof build ran separately. The timed program uses `-O3` and
`--unproved`. The timing harness and comparison are runtime checks.

## Reproduce the comparison

Use a Linux x86-64 environment with Python 3.12 and the repository’s usual build prerequisites. From the repository root run

```sh
set -e
mkdir -p .work/bench
python3.12 -m venv .work/bench/venv
.work/bench/venv/bin/python -m pip install numpy==2.5.5 scipy==1.18.1
./run build-workload > .work/bench/workload
chmod +x .work/bench/workload
.work/bench/venv/bin/python -B benches/measure.py .work/bench/workload
```

Append `--smoke` to the last command for a single correctness check.
