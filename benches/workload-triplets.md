# Building a sparse catalog from triplets

[Latest comparison · Scoring products with zero-padded weights](workload-padding.md)

The [previous optimization](workload-finite.md) cached whether all
stored values were finite. That saved work on every transpose product
but added a pass during construction. We kept that check and changed
how [the constructor](../src/build.rt) groups entries.

`Sparse::from_triplets` now reads column indices directly from the
input and scatters compressed columns back into rows. It still adds
duplicate values in input order. Two intermediate lists of triplets
are gone. Each held 2,359,296 entries of 24 bytes on x86-64, or
54 MiB. They were allocated at different times, so adding their sizes
would overstate the reduction in peak memory. Transpose now uses the
same direct scatter, and `to_triplets` emits row-first coordinates
without copying the result to swap each pair.

## From input to a first recommendation

We compared [the version before caching](https://github.com/alexvresearch/rattle-sparse-matrices/tree/a030d9475c4491d2e440ef3c0c6669a667059d14),
[the version with caching](https://github.com/alexvresearch/rattle-sparse-matrices/tree/96ade5672e4794534825f08175323950c54b4354) and this revision.
Each batch of twelve rounds used all six execution orders twice.
Medians below are in milliseconds.

| Batch | Build | Construction | First score | Construction and first score | Second score |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | Before caching | 72.700 | 17.813 | 90.613 | 16.672 |
| 1 | With caching | 74.556 | 15.935 | 90.408 | 14.895 |
| 1 | Direct scatter | 69.890 | 15.867 | 85.582 | 14.814 |
| 2 | Before caching | 64.864 | 17.542 | 82.703 | 16.576 |
| 2 | With caching | 65.872 | 15.549 | 81.638 | 14.796 |
| 2 | Direct scatter | 61.254 | 15.788 | 76.920 | 14.787 |

Construction took 6.3–7.0% less time than the previous revision and
3.9–5.6% less than the version before caching by batch median.
It took less time than the previous revision in
24 of 24 rounds and less than the version before
caching in 24 of 24. Construction and the first
request together beat the previous revision in
24 of 24 rounds.

The input was ready before the timer started. We marked the end of
construction and the end of the first request on one clock, then timed
a second request separately. The combined median can differ from the
sum of the two medians. All 32,768 scores matched SciPy exactly.
[Timings, stage checks and five weight densities](workload-triplets-controls.json)

## Scoring an existing matrix

Each row reports the median and range of seven rounds of the
[same workload](workload.md). Time changes are relative to the
[previous revision](https://github.com/alexvresearch/rattle-sparse-matrices/tree/96ade5672e4794534825f08175323950c54b4354).

| Run | Before (ms) | After (ms) | SciPy CSR (ms) | Time change |
| --- | ---: | ---: | ---: | ---: |
| First | 14.841 (14.742–15.103) | 14.991 (14.518–15.131) | 16.524 (16.251–17.970) | +1.0% |
| Repeat | 14.870 (14.659–14.977) | 14.898 (14.761–15.097) | 16.354 (16.242–16.798) | +0.2% |

The new build took less time in 4 of 14 paired rounds.

[Samples, checks and binary hashes](workload-triplets.json) · [Driver](revisions.py)

This timer excludes construction. The scoring algorithm is unchanged.
The score-only median rose by 0.15 ms in the first batch and 0.03 ms
in the second. The new build beat SciPy CSR in 14 of 14 rounds.
The second request in the separate construction test was within 0.1 ms
of the previous version in both batches.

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

For the construction comparison, use the same Python environment.
The following commands build separate temporary copies, preserving
the original scoring benchmark in your checkout. Run from a commit
that contains this change and has both earlier revisions locally.

```sh
set -eu
d=$(mktemp -d)
for rev in a030d94 96ade56 HEAD
do
    mkdir "$d/$rev"
    git archive "$rev" | tar -x -C "$d/$rev"
    cp benches/construction.rt "$d/$rev/benches/workload.rt"
    (cd "$d/$rev" && ./run build-workload) > "$d/$rev.elf"
    chmod +x "$d/$rev.elf"
done
python3 benches/triplets.py "$d/a030d94.elf" "$d/96ade56.elf" "$d/HEAD.elf"
```

[Construction program](construction.rt) · [Three-build driver](triplets.py)
