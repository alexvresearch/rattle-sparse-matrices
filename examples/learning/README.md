# Train on sparse rows

Both examples use local checkouts of Machine Learning and Linear Algebra.
Use Git, tar and Docker with Linux x86-64 and AVX2 support. Start in a
fresh directory and use the unreleased Sparse Matrices `main` branch.

```sh
git clone https://github.com/alexvresearch/rattle-sparse-matrices.git
git clone https://github.com/alexvresearch/rattle-machine-learning.git
git clone https://github.com/alexvresearch/rattle-linear-algebra.git
git -C rattle-machine-learning checkout --detach 556aaa33e6d360d13f54c667efd82e8d967cf1c3
git -C rattle-linear-algebra checkout --detach 1e594681bcc3403b2f99b8396d303d40179c842b
cd rattle-sparse-matrices
examples/learning/run.sh ../rattle-machine-learning ../rattle-linear-algebra
examples/learning/run.sh ../rattle-machine-learning ../rattle-linear-algebra grouped
```

The first command runs the [delivery example](main.rt). It holds out one
customer at a time and reports the mean absolute error. The second runs
[grouped ridge regression](grouped.rt). The runner compiles the examples
without proofs and can run offline once the compiler image is cached.

## Read the grouped predictions

Each of three shops contributes four consecutive records. The program
holds out each shop in turn. It prints 12 lines in original row order,
with four fields separated by `|`.

```text
row index | feature count | predicted quantity | predicted minutes
```

The index starts at zero. The feature counts are 8, 8 and 7 for the three
folds. Each fold fits its own site and shift vocabulary on the eight
training records. The last shop is the only one with the `closed` shift,
so that shift gets no indicator when the last shop is held out. The size
column stays unscaled. Each record contributes at most three stored values.

Both ridge fits use the same compressed rows, a penalty of 0.5 and no
intercept. The example checks convergence, then scores both targets with
one `apply_block` call. It serializes the quantity model and its vocabulary
to RMC1 bytes, reads those bytes back in memory and checks each restored
prediction against the block result within `1e-12`. The minutes model stays
in memory without serialization.
