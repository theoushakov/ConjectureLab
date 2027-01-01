# ConjectureLab

A lightweight, dependency-free Python toolkit for **experimental combinatorics**.
Describe a finite search space, express a conjecture as a predicate, and search
for counterexamples. The goal is reproducible mathematical experiments, not
automated theorem proving.

ConjectureLab currently supports simple graphs, binary matrices, and balanced
ball distributions. It includes exact search, optional symmetry reduction,
local counterexample minimization, and an exact-cover backend with an optional
C++20 implementation.

## Quick start

Python 3.10+ is required. No runtime dependencies.

```bash
python -m pip install -e .
python -m conjecturelab graphs
python -m conjecturelab matrices
python -m conjecturelab balls --size 3 --cols 3
```

All three commands emit JSON with the parameters, search status, counts, and
any counterexample. Use `--labelled` to enumerate without symmetry reduction
or `--budget N` to bound the number of enumerated representatives.

## Python API

### Graphs: find an odd cycle

The deliberately false assertion "every connected triangle-free graph is
bipartite" is a useful sanity check.

```python
from conjecturelab import GraphSpace, Status, search

result = search(
    GraphSpace(vertices=5, connected=True, up_to_isomorphism=True),
    conjecture=lambda g: g.chromatic_number() <= 2,
    admissible=lambda g: g.triangle_free(),
)

assert result.status is Status.FOUND
print(result.counterexample.to_dict())  # a 5-cycle
```

Graphs are immutable and use an integer bitmask. They support exact chromatic
number, connectivity, adjacency, degree and triangle tests. Canonicalization
orders vertices by degree, then checks permutations within degree classes.

### Binary matrices: test a matching conjecture

A square binary matrix with no zero row or column need not contain a
permutation matrix in its support.

```python
from conjecturelab import BinaryMatrixSpace, search

result = search(
    BinaryMatrixSpace(3, 3, up_to_permutation=True),
    conjecture=lambda a: a.matching_size() == a.rows,
    admissible=lambda a: (
        a.rows == a.cols and min(*a.row_sums(), *a.col_sums()) > 0
    ),
)
print(result.counterexample.to_dict())
```

The matrix implementation supports exact maximum matching via augmenting
paths. Equivalence is under independent permutations of rows and columns:
enumerate permutations of the smaller dimension and sort the other.

### Research example: the balls conjecture

There are n children and k colors. Each child owns exactly k balls, and each
color occurs exactly n times overall. Can one make every child own one ball
of every color by simultaneously swapping disjoint pairs of balls? A ball
can participate in at most one exchange.

Represent an instance by an n-by-k nonnegative integer matrix A with every
row sum k and every column sum n.

```python
from conjecturelab import BallDistribution, BallSpace, search, solve_balls

a = BallDistribution(((3, 0, 0), (0, 3, 0), (0, 0, 3)))
witness = solve_balls(a)
assert witness is not None and witness.verify(a)
print(witness.to_dict())

result = search(
    BallSpace(children=3, colors=3, up_to_permutation=True),
    conjecture=lambda a: solve_balls(a) is not None,
)
print(result.status, result.checked)
```

**Exact reduction.** Introduce one exact-cover column for each original ball
and one for each destination (child, color) slot. A candidate row corresponds
to either:

- keeping one ball with its owner (one token and one destination slot), or
- swapping two balls between different children (two tokens and two slots,
  using the colors after the exchange).

An exact cover selects each ball once and fills each slot once, so it defines
a valid simultaneous swap schedule. Conversely, any schedule gives an exact
cover; same-color swaps or swaps within one child can be replaced by keeping
the two balls, without changing the final color multiset.

The solver branches on the uncovered column with the fewest compatible
candidate rows and memoizes failed remaining-column masks. Every returned
witness is checked independently. The generator enumerates all balanced
matrices recursively using bounded integer compositions and remaining column
capacities. Optional row/column symmetry reduction is exact.

Example witnesses list pairs of stable, zero-based ball IDs. IDs are assigned
in child-major order, then color-major order, with repeated copies consecutive.
All unlisted balls stay where they are.

The 3-by-3 case has 55 labelled distributions and 5 equivalence classes.
All pass the exact solver. A larger run also checked all 10,147 labelled
4-by-4 distributions (43 equivalence classes), with no counterexample.

| Children × colors | Labelled distributions | Symmetry classes | Counterexample |
| --- | ---: | ---: | --- |
| 3 × 3 | 55 | 5 | None |
| 4 × 4 | 10,147 | 43 | None |

Raw JSON results are in [experiments/](experiments/). Reproduce the larger
labelled experiment with:

```bash
python -m conjecturelab balls --size 4 --cols 4 --labelled
```

**Finite experiments do not establish the general conjecture.** More examples
are in `examples/`.

## Search semantics

| Status | Meaning |
| --- | --- |
| `FOUND` | An admissible object violates the predicate. |
| `EXHAUSTED` | No violation among all objects yielded by the finite space. |
| `BUDGET` | More objects exist, but the specified enumeration budget was reached. |

`examined` counts yielded representatives (including inadmissible ones);
`checked` counts conjecture evaluations in the initial search.
`reduction_checks` counts predicate evaluations during minimization, separately
from the enumeration budget. A budget does not bound runtime, internal
canonicalization work, or minimization. Checking whether more objects remain
can require fetching one extra representative.

By default, the first counterexample is greedily reduced to a local minimum
under the space's reductions. For graphs this means vertex and edge deletion;
for matrices, row or column deletion (including paired deletion) and clearing
ones; for ball distributions, deletion of a rainbow child or a color held
once by each child. The admissibility predicate and structural space constraints
are maintained. Reduction can change dimensions: use an admissibility predicate
if a fixed size is required. Local minimality is **not** global minimality.

Symmetry reduction is opt-in in the Python API. It is valid only if both the
conjecture and admissibility predicates are invariant under the corresponding
relabelings. This implementation enumerates labelled objects and deduplicates
their canonical keys; it reduces predicate evaluations, not the underlying
size of the labelled search. Factorial canonicalization and exponential
enumeration make it suitable for small instances.

## Add a new mathematical domain

Implement the `Space[T]` protocol:

```python
class MySpace:
    def objects(self):
        ...  # yield each finite object, or one representative per symmetry class

    def reductions(self, obj):
        ...  # yield smaller admissible structural candidates

    def measure(self, obj):
        ...  # well-founded lexicographic tuple of nonnegative integers
```

Then pass the space and a predicate to `search`. The library is deliberately
independent of a particular SAT solver or graph package. Predicates should be
deterministic and side-effect-free; exceptions are not treated as violations.

## Optional C++20 backend

The Python exact-cover solver is the reference implementation and works with
arbitrary-width integer masks. The native implementation uses 64-bit masks
and automatically falls back to Python for larger covers. The rest of the
API stays the same.

To build the optional extension locally (requires a C++20 compiler and CMake):

```bash
python -m pip install -e . pybind11
cmake -S native -B build/native -Dpybind11_DIR="$(python -m pybind11 --cmakedir)"
cmake --build build/native --config Release
cmake --install build/native --config Release --prefix "$PWD/src"
python -m unittest discover -s tests -v
```

The installed extension is detected on import. Native code releases the GIL
during exact cover. Both backends implement the same contract; the native
64-column limit corresponds to at most 32 balls for the balls application.

## Development

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
g++ -std=c++20 -O2 native/test_exact_cover.cpp -o /tmp/test_exact_cover
/tmp/test_exact_cover
```

The Python tests check known enumeration counts, relabeling invariance, exact
coloring and matching against independent brute-force calculations, exhaustive
ball schedules on small instances, exact-cover solutions and negative cases,
budget semantics and minimization.

GitHub Actions is configured to run Python tests on Python 3.10-3.13 and test
the optional compiled backend on Linux. It will run after the repository is
pushed to GitHub.

## Roadmap

- Canonical augmentation instead of post-generation deduplication
- Constraint-driven generators, SAT/SMT, and randomized local search
- Search checkpoints and parallel enumeration
- Faster graph and matrix kernels behind the same Python API

## License

MIT. See [LICENSE](LICENSE).
