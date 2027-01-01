"""Immutable binary matrices; exact row/column symmetry reduction."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import permutations


@dataclass(frozen=True)
class BinaryMatrix:
    rows: int
    cols: int
    mask: int = 0

    def __post_init__(self):
        if min(self.rows, self.cols) < 1 or not 0 <= self.mask < (1 << (self.rows * self.cols)):
            raise ValueError("invalid matrix dimensions or mask")

    @classmethod
    def from_rows(cls, values):
        values = tuple(tuple(row) for row in values)
        if not values or not values[0] or any(len(row) != len(values[0]) for row in values):
            raise ValueError("expected a nonempty rectangular matrix")
        if any(v not in (0, 1) for row in values for v in row):
            raise ValueError("entries must be binary")
        return cls(len(values), len(values[0]),
                   sum(int(v) << i for i, v in enumerate(v for row in values for v in row)))

    def values(self):
        return tuple(tuple((self.mask >> (i * self.cols + j)) & 1
                           for j in range(self.cols)) for i in range(self.rows))

    def transpose(self):
        return BinaryMatrix.from_rows(zip(*self.values()))

    def row_sums(self):
        return tuple(map(sum, self.values()))

    def col_sums(self):
        return self.transpose().row_sums()

    def matching_size(self):
        """Maximum bipartite matching by augmenting paths."""
        values = self.values()
        owner = [-1] * self.cols

        def augment(i, seen):
            for j, v in enumerate(values[i]):
                if v and j not in seen:
                    seen.add(j)
                    if owner[j] < 0 or augment(owner[j], seen):
                        owner[j] = i
                        return True
            return False

        return sum(augment(i, set()) for i in range(self.rows))

    def canonical_key(self):
        """Exact equivalence under independent row and column permutations."""
        # Enumerate permutations of the smaller dimension; sort the other.
        a = self if self.cols <= self.rows else self.transpose()
        values = a.values()
        return min(tuple(sorted(tuple(row[j] for j in p) for row in values))
                   for p in permutations(range(a.cols)))

    def to_dict(self):
        return {"type": "binary_matrix", "values": [list(r) for r in self.values()]}


@dataclass(frozen=True)
class BinaryMatrixSpace:
    rows: int
    cols: int
    up_to_permutation: bool = False

    def __post_init__(self):
        if min(self.rows, self.cols) < 1:
            raise ValueError("dimensions must be positive")

    def objects(self):
        seen = set()
        for mask in range(1 << (self.rows * self.cols)):
            a = BinaryMatrix(self.rows, self.cols, mask)
            if self.up_to_permutation:
                key = a.canonical_key()
                if key in seen:
                    continue
                seen.add(key)
            yield a

    def measure(self, a: BinaryMatrix):
        return (a.rows + a.cols, a.mask.bit_count())

    def reductions(self, a: BinaryMatrix):
        values = a.values()
        if a.rows > 1:
            for i in range(a.rows):
                yield BinaryMatrix.from_rows(r for j, r in enumerate(values) if j != i)
        if a.cols > 1:
            for j in range(a.cols):
                yield BinaryMatrix.from_rows(r[:j] + r[j+1:] for r in values)
        if a.rows > 1 and a.cols > 1:
            for i in range(a.rows):
                for j in range(a.cols):
                    yield BinaryMatrix.from_rows(r[:j] + r[j+1:]
                                                for k, r in enumerate(values) if k != i)
        for i in range(a.rows * a.cols):
            if a.mask >> i & 1:
                yield BinaryMatrix(a.rows, a.cols, a.mask ^ (1 << i))
