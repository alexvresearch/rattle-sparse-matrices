# Skipping finite rows with zero weight

[Latest comparison · Scoring products with zero-padded weights](workload-padding.md)

When a weight is zero, [transpose multiplication](../src/vectors.rt)
checks the row for nonfinite entries. A finite row can be skipped
without touching the destination columns. A row that contains an
infinity or NaN still goes through the original multiply and add loop.
Nonzero weights also keep the original path.

Each row reports the median and range of seven rounds of the
[same workload](workload.md). The reduction is relative to the
[previous revision](https://github.com/alexvresearch/rattle-sparse-matrices/tree/67c0dff8847c7ede63d662a81ef97f21a518c1cf).

| Run | Before (ms) | After (ms) | SciPy CSR (ms) | Reduction |
| --- | ---: | ---: | ---: | ---: |
| First | 18.156 (17.995–18.281) | 16.657 (16.430–17.034) | 16.758 (16.414–17.535) | 8.3% |
| Repeat | 18.036 (17.797–18.543) | 16.787 (16.510–16.983) | 16.512 (15.892–16.994) | 6.9% |
| Confirmation | 18.276 (17.934–18.602) | 16.671 (16.478–16.786) | 16.552 (16.312–16.806) | 8.8% |

The new build took less time in 21 of 21 paired rounds.

[Samples, checks and binary hashes](workload-zero.json) · [Driver](revisions.py)

All 32,768 scores matched SciPy CSR exactly. The workload includes
three rounds of forward and transpose multiplication on the same
98,304 shopping histories. The initial scores have only four nonzero
entries. Denser inputs leave fewer rows to skip. The paired ranges
overlap SciPy's, so these results do not establish a lead over SciPy.

## Why either sign of zero works

A finite value multiplied by either zero gives a
[signed zero](../proofs/ZeroProduct.antt). Each column starts at
positive zero. The [addition proof](../proofs/SignZero.antt) shows
that its running sum cannot become negative zero. The sum fits binary64
and any NaN has the canonical representation. Under these conditions,
[adding either zero](../proofs/ZeroAdd.antt) preserves the sum.
The [row proof](../proofs/Neutral.antt) applies that fact to each stored
entry. The original contract still specifies every multiply and add.

The [runtime tests](../tests/operations.rt) cover exact cancellation,
the smallest subnormal, underflow, both signs of zero, infinity and NaN.

## Reproduction

Build `./run build-workload` in each checkout using the
[workload instructions](workload.md). From this checkout run
`python3 benches/revisions.py /path/to/before /path/to/after` with
the two executables and the same Python dependencies.

On 27 December 2026 we used translated x86-64 Linux containers on an
Apple M4 Pro with eight virtual CPUs. The driver discards a warmup
round, rotates program order and starts each round in a fresh process.
It checks that the two builds print identical results and compares
them against the reference. We ran the proofs separately from the
`-O3 --unproved` timing builds. Results apply to this workload and host.
