# Scoring products with zero-padded weights

[Matrix-vector products](../src/vectors.rt) can stop reading a row once
all the remaining weights are zero. Columns are sorted within a row.
For a finite matrix, the [proof](../proofs/Vectors.antt) shows that
stopping here gives the same result as evaluating the full dot product.

The check pays off most when the first few columns contain all the
active weights. We scan backwards through the vector only if the matrix
is finite, averages at least 16 stored entries per row and has at least
as many entries as columns. We use the shorter loop when the active
prefix ends before the midpoint. Other inputs use the usual dot product.
In particular, a stored infinity or NaN still contributes even when
its weight is zero.

## Catalog scores

The first of three rounds starts from four items, all at or below
column 8,129 of 32,768. We time all three rounds on an existing matrix
of 98,304 shopping histories. All 32,768 scores matched both previous
builds and SciPy exactly.

Each row reports the median and range of seven rounds of the
[same workload](workload.md). Time changes are relative to the
[previous revision](https://github.com/alexvresearch/rattle-sparse-matrices/tree/c7fecf4b8fcc0f86f8ecb17d9d16096c20236ad7).

| Run | Before (ms) | After (ms) | SciPy CSR (ms) | Time change |
| --- | ---: | ---: | ---: | ---: |
| First | 14.803 (14.733–15.291) | 13.875 (13.643–14.385) | 16.385 (16.185–17.535) | -6.3% |
| Repeat | 14.734 (14.580–14.840) | 13.654 (13.218–13.823) | 15.992 (15.640–16.254) | -7.3% |

The new build took less time in 14 of 14 paired rounds.

[Samples, checks and binary hashes](workload-padding.json) · [Driver](revisions.py)

### Checking the earlier regression

[Direct scatter](workload-triplets.md) sped up construction, but its
scoring medians rose slightly. We compared this change directly
with the [revision before direct scatter](https://github.com/alexvresearch/rattle-sparse-matrices/tree/96ade5672e4794534825f08175323950c54b4354), using the same
inputs and the same candidate binary. Each row has seven rounds.

| Run | Before (ms) | After (ms) | SciPy CSR (ms) | Time change |
| --- | ---: | ---: | ---: | ---: |
| First | 14.674 (14.526–15.825) | 13.738 (13.545–13.947) | 16.029 (15.876–16.126) | -6.4% |
| Repeat | 14.693 (14.377–15.248) | 13.639 (13.572–13.758) | 16.005 (15.749–16.206) | -7.2% |

The current build was faster in 14 of 14 pairs against that revision.
In a separate instrumented build, the three forward products together
took 5.998 ms before and 4.927 ms after.
The corresponding transpose products took 4.922 and 4.937 ms.

### Building and using the matrix

The [three-build driver](triplets.py) measures construction and two
successive scores in one process. Each of the six orders ran twice.
The table reports medians in milliseconds. The combined time is measured
directly, so it can differ from the sum of the two medians.

| Build | Construction | First score | Construction and first score | Second score |
| --- | ---: | ---: | ---: | ---: |
| Before direct scatter | 67.095 | 15.373 | 82.461 | 14.620 |
| Direct scatter | 62.657 | 15.462 | 78.162 | 14.583 |
| With prefix products | 62.377 | 14.531 | 77.169 | 13.554 |

## When the shortcut helps

We compared forward products with eight weight patterns and seven
matrix shapes. Each result matched a full left-to-right dot product.
Here are the percentage changes in median time for four patterns over
5 rounds. Negative means faster. Row length counts
triplets before duplicate columns are combined.

| Triplets per row | Dense | First quarter active | Just under half active | All zero |
| ---: | ---: | ---: | ---: | ---: |
| 4 | -2.2% | +0.2% | -0.6% | +0.0% |
| 8 | +0.9% | -1.9% | +6.7% | +9.2% |
| 12 | +1.7% | +4.0% | +1.1% | -0.6% |
| 17 | +1.7% | -26.8% | -10.8% | -86.0% |
| 21 | -9.8% | -35.4% | -20.1% | -87.8% |
| 32 | -4.7% | -49.5% | -28.1% | -89.1% |
| 256 | -0.2% | -57.8% | -43.2% | -95.3% |

Short rows stayed on the original path. Their times fluctuated in
both directions. This workload favors long runs of trailing zeros.
Scattered zeros and dense weights do not give the same opportunity.

[Earlier revision, stages, construction and control samples](workload-padding-controls.json)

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

To repeat the construction comparison, use the [construction program](construction.rt)
and the commands in the [earlier report](workload-triplets.md) with
`96ade56`, `c7fecf4` and this revision, in that order.
