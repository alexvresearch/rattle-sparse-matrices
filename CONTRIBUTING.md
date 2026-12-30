# Contributing to Rattle Sparse Matrices

## Run the checks

Use Docker with Linux x86-64 and AVX2. On Apple silicon it runs under
translation. The [runner](run) pins the Rattle image and streams the source
into it. To use your own build of the compiler instead, set
[`RATTLE_SOURCE`](docs/install.md#use-a-compiler-that-you-built).

| Command | What it checks |
| --- | --- |
| `./run test` | [Every operation](tests/operations.rt) against the same work on all cells, and [the solvers](tests/solvers.rt) on awkward systems |
| `./run test-optimized` | The same programs built with `-O3` |
| `./run tests/market.rt`, `./run tests/market_values.rt` | Matrix Market patterns and values, malformed records and limits. Compare the same fixtures with `python3 tests/scipy_market.py` using SciPy. |
| `./run tests/blocks.rt` | Blocks and diagonals, written and read back. Pipe the output to `python3 tests/scipy_blocks.py` to compare it with SciPy. |
| `./run tests/arrays.rt` | COO and CSR with each index type, size estimates, and random edits against a full table. |
| `./run tests/migration.rt` | 400 random matrices built, converted, gathered and scored. Pipe the output to `python3 tests/scipy_migration.py` to compare every number with SciPy. |
| `./run prove` | The proofs of the whole library |
| `./run consumer` | A [separate project](tests/consumer) that imports the library and proves with its contracts |
| `./run check` | Tests, examples and proofs |
| `./run benches/speed.rt` | [Times of common tasks](benches/README.md) |

Tests, examples and benchmarks are built without proofs, and the compiler
prints a note about it. Check the exit status of `./run prove` for the library.

## Change or add something

1. Write what it returns in [specs](specs) first. Every function has a contract, without exceptions.
2. Add it to the [tests](tests). A new solver needs awkward systems too, since a proof doesn't show that a method settles.
3. Update the [API reference](API.md) and the [changelog](CHANGELOG.md).

The code is plain Rattle. No file uses the Rust dialect.

## Proof coverage

Every function has a proved contract, public or not. The proofs also rule out
bad indices, integer overflow, endless loops and panics.

| Part | What is proved |
| --- | --- |
| [The matrix](src/matrix.rt) | Column indices increase within each row and stay in bounds. The cached flag equals the finiteness check over the stored entries. |
| [Rows](specs/Rows.antt), [shapes](specs/Shapes.antt) | The entries of each row of a result, with every error |
| [Matrix Market files](proofs/Market.antt) | The reader gives what the [grammar](specs/Market.antt) says for every input. The file of a finite matrix reads back as the same shape and entries, bit for bit. |
| [Compressed columns](proofs/Compressed.antt) | Conversion in both directions preserves the dimensions and the presence and value of every entry. |
| [Moving](specs/Moving.antt) | Transposing and sorting triplets keep every value in its order |
| [Vectors](specs/Vectors.antt), [products](specs/Products.antt) | Each cell as a chain of 64-bit products and sums in a fixed order |
| [Solvers in rounds](specs/Solving.antt) | Every number after each round, when it stops, and `settled` |
| [Elimination](specs/Factors.antt) | Which row is the pivot of each column, every step, and the finite solution or exact error for direct, factored and triangular solves |

### What is not proved

- How near a rounded result is to the real one. The [solver tests](tests/solvers.rt) measure it.
- That a solver settles. Read `settled` and `error`.
- That a matrix is symmetric. `conjugate_gradients` doesn't check it.
- Which NaN a result is. The contracts treat them all as one.
- Speed and memory. The proofs rely on the toolchain and its standard library.

## Copied proofs

[proofs/Floats](proofs/Floats) proves that a printed float reads back exactly.
The files come from the core library of [Rattle](https://github.com/anthropics/rattle),
which other crates can't import. They are under the Apache License 2.0 and keep
their copyright lines. Only the names of the imported modules were changed.
