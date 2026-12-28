# Walking sparse rows in pairs

[Latest comparison · Scoring products with zero-padded weights](workload-padding.md)

The [vector routines](../src/vectors.rt) consume up to two stored
entries on each pass through a row. The second update uses the result
of the first. This reduces loop overhead while keeping the order of
floating-point operations, including the final entry in an odd-length
row. No transpose or extra copy is needed.

Each row reports the median and range of seven rounds of the
[same workload](workload.md). The reduction is relative to the
[previous revision](https://github.com/alexvresearch/rattle-sparse-matrices/tree/313a68340a58b687047bdc154553bf3a86fdd858).

| Run | Before (ms) | After (ms) | SciPy CSR (ms) | Reduction |
| --- | ---: | ---: | ---: | ---: |
| First | 18.762 (18.264–19.234) | 18.241 (18.194–18.609) | 16.846 (16.648–18.383) | 2.8% |
| Repeat | 19.220 (18.630–19.806) | 18.608 (18.093–19.038) | 17.243 (16.683–17.619) | 3.2% |
| Confirmation | 18.816 (18.512–19.443) | 18.277 (18.069–18.440) | 16.939 (16.822–17.451) | 2.9% |

The new build took less time in 19 of 21 paired rounds.

[Samples, checks and binary hashes](workload-pairs.json) · [Driver](revisions.py)

The request uses the same 2,359,296 clicks from 98,304 users, four seen
items and three scoring rounds. All 32,768 scores matched SciPy exactly.
SciPy 1.18.1 CSR had the lower median in each batch. Both libraries used
their usual index layouts. Graph construction stayed outside the timer.

The proofs preserve the original left-to-right definitions of the dot
product, scaled row addition and row sum. The [tests](../tests/operations.rt)
also cover cancellation, empty rows and a stored zero multiplied by infinity.

## Reproduction

Set up the [original environment](workload.md#reproduce-the-comparison).
From the repository root, build both versions and run

```sh
set -e
base=$(mktemp -d)
git archive 313a68340a58b687047bdc154553bf3a86fdd858 | tar -x -C "$base"
(cd "$base" && ./run build-workload) > .work/bench/before
./run build-workload > .work/bench/after
chmod +x .work/bench/before .work/bench/after
.work/bench/venv/bin/python -B benches/revisions.py .work/bench/before .work/bench/after
```

The driver discards a preliminary round and rotates the two Rattle builds
and SciPy across seven fresh processes. It checks both Rattle outputs
for equality and compares every score to the reference. Each program
warms up before timing. Proof checks ran separately from the optimized
builds used for measurement.

These runs used translated x86-64 Linux on an Apple M4 Pro with eight
virtual CPUs on 27 December 2026. Other machines and sparsity patterns
can give different results.
