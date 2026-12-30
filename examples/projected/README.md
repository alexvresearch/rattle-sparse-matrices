# Solve a small projection and check it against the sparse matrix

From the sparse repository root, provide a local Linear Algebra clone
containing commit `032fffc70095f269f767327ad40e264403e80a55`.

```sh
git clone https://github.com/alexvresearch/rattle-linear-algebra.git ../rattle-linear-algebra
examples/projected/run.sh ../rattle-linear-algebra
```

The runner uses Git and tar to package that revision and the local sparse
sources. It leaves both working trees unchanged. It uses the same compiler
setup as `./run` and builds this optional example with `--unproved`.
The sparse library itself has no Linear Algebra dependency.

[The caller](main.rt) builds a dense matrix only for the projection. Its
row and column counts come from the left and right bases. A final
superdiagonal entry can extend the projection by one column. Dropping it
in the rank-one example would give 3 instead of 5.

The caller passes the leading `svd.rank()` singular values and corresponding
columns of both factors to `lift_singular_triplets`. This uses the dense
solver's default numerical rank threshold. The absolute `1e-12` cutoff
passed to `bidiagonalize` controls when basis expansion stops.

Each output line gives σ, ‖Av − σu‖₂ and ‖Aᵀu − σv‖₂, recomputed from
the original sparse matrix. Check **both** residuals before using a result.

| Input | Steps requested | Expected outcome |
| --- | ---: | --- |
| 3 × 2 with diagonal 3, 4 | 1 | σ ≈ 3.67 and left residual ≈ 0.915 despite a small right residual |
| Same matrix | 2 | σ = 4 and 3, both residuals below 1e-11 |
| 2 × 3 with one nonzero row [3, 4, 0] | 2 | σ = 5, both residuals below 1e-11 |
| Same matrix, start in the null space | 2 | No candidates and no output line |

The example also solves a tall matrix with values separated by 2⁻¹⁴.
It audits the same solution twice. With a required gap of 0.00005 the
audit accepts both candidates. With 0.00007 it reports `Cluster`.
The check uses both residuals and the supplied orthonormal bases. It
does not establish that those bases came from a specific reduction.

A small residual checks an individual triplet. A single start can miss
entire singular directions, so the number of candidates need not equal
the rank of the sparse matrix.
