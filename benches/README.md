# Benchmarks

[Latest comparison · Scoring products with zero-padded weights](workload-padding.md)

[Previous comparison · Building a sparse catalog from triplets](workload-triplets.md)

[Previous comparison · Checking stored values once per matrix](workload-finite.md)

[Previous comparison · Skipping finite rows with zero weight](workload-zero.md)

[Previous comparison · Walking sparse rows in pairs](workload-pairs.md)

See [personalized catalog scoring](workload.md) for a complete request compared with SciPy CSR.

Times in milliseconds on one core. Lower is faster.

| A million entries in 100,000 × 100,000 | Rattle |
| --- | ---: |
| Build from triplets | 12.2 |
| Transpose | 4.9 |
| Times a vector | 1.0 |
| Transposed times a vector | 1.3 |
| Sum of two | 4.3 |
| Times itself | 184 |

| Smaller matrices | Rattle | NumPy, all cells |
| --- | ---: | ---: |
| 2,000 × 2,000 with 1% stored, times a vector | 0.02 | 0.66 |
| 2,000 × 2,000 with 1% stored, times itself | 9.2 | 570 |
| Plate of 45 × 45 points, `solve` | 13.4 | 206 |
| The same with conjugate gradients | 1.8 | |
| The same with factors from before | 0.2 | |
| Plate of 300 × 300 points, conjugate gradients | 530 | |

Each time is the best of 3 to 9 runs. NumPy 2.3.5 works on every cell with one
OpenBLAS thread, so this shows what the zeros cost and not how the library
compares with SciPy's sparse matrices. The sums that both print are the same.

Both ran in Linux x86-64 Docker under Rosetta on an Apple M4 Pro, so expect other
ratios on an x86-64 machine. OpenBLAS may gain more from native AVX2.

## Reproduce

```sh
./run benches/speed.rt
OPENBLAS_NUM_THREADS=1 python3 benches/numpy_speed.py
```
