# Checking stored values once per matrix

[Latest comparison · Scoring products with zero-padded weights](workload-padding.md)

A sparse matrix now records whether all its stored entries are finite.
The [constructor invariant](../src/matrix.rt) checks the final values.
Two finite triplets can sum to infinity, and selecting rows can remove
the last infinity from a matrix. Both cases have [tests](../tests/operations.rt).

For a finite matrix, [transpose multiplication](../src/vectors.rt) can skip
a row with zero weight without reading its entries. When the matrix contains
an infinity or NaN, it still checks each zero-weight row before skipping it.
The [row proof](../proofs/Neutral.antt) and [signed-zero argument](workload-zero.md)
cover both signs of zero. Nonzero weights use the same arithmetic as before.

## Scoring an existing catalog

Each row reports the median and range of seven rounds of the
[same workload](workload.md). The reduction is relative to the
[previous revision](https://github.com/alexvresearch/rattle-sparse-matrices/tree/a030d9475c4491d2e440ef3c0c6669a667059d14).

| Run | Before (ms) | After (ms) | SciPy CSR (ms) | Reduction |
| --- | ---: | ---: | ---: | ---: |
| First | 16.334 (16.045–16.594) | 14.663 (14.406–15.730) | 16.003 (15.694–16.348) | 10.2% |
| Repeat | 16.793 (16.570–17.065) | 14.979 (14.850–15.170) | 16.411 (16.179–16.868) | 10.8% |

The new build took less time in 14 of 14 paired rounds.

[Samples, checks and binary hashes](workload-finite.json) · [Driver](revisions.py)

All 32,768 item scores matched SciPy CSR exactly. The new build took less
time than SciPy in 13 of 14 rounds. The timed region starts after both
implementations have constructed the matrix.

## How much does construction cost?

Building a matrix now includes one more pass over the stored entries.
We timed construction and the first two requests separately using the
same catalog. The table gives medians in milliseconds across eleven
alternating pairs, after one warmup pair. The input triplets were generated
before timing. Each request recomputed every score.

| Operation | Before (ms) | After (ms) |
| --- | ---: | ---: |
| Build from triplets | 63.514 | 64.744 |
| First request | 17.429 | 15.533 |
| Build and first request together | 81.256 | 80.577 |
| Repeat request | 16.445 | 14.749 |

The extra construction cost absorbed much of the saving for one request.
Neither build consistently won that combined measurement. Reusing the
matrix makes the improvement easier to see. The combined time has its own
timer, so its median can differ from the sum of the first two medians.

## How much do the weights matter?

In a separate instrumented run, the three transpose products together took
6.859 ms before and 4.993 ms after. We also timed a single
transpose product on the catalog with five proportions of nonzero weights.
All output vectors matched the previous build exactly. Each cell is the
median of seven runs after warmup.

| Nonzero weights, approximately | Before (ms) | After (ms) |
| --- | ---: | ---: |
| 0% | 2.384 | 0.128 |
| 1% | 1.977 | 0.160 |
| 10% | 1.993 | 0.523 |
| 50% | 2.284 | 1.543 |
| 100% | 2.865 | 2.847 |

The largest gains come when many weights are zero. With dense weights
every row still contributes. [Control samples](workload-finite-controls.json)
include the individual timings and output digests.

## Reproduction

Build `./run build-workload` in each checkout using the
[workload instructions](workload.md). From this checkout run
`python3 benches/revisions.py /path/to/before /path/to/after` with
the two executables and the same Python dependencies.

On 28 December 2026 we used translated x86-64 Linux containers on an
Apple M4 Pro with eight virtual CPUs. The driver discards a warmup
round, rotates program order and starts each round in a fresh process.
It checks that the two builds print identical results and compares
them against the reference. We ran the proofs separately from the
`-O3 --unproved` timing builds. Results apply to this workload and host.
