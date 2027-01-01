"""The balls conjecture: balanced distributions and disjoint simultaneous swaps.

Every child owns k balls; every one of k colors occurs n times globally.
Can pairwise disjoint swaps give every child exactly one ball of every color?
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import permutations
from ._backend import exact_cover


@dataclass(frozen=True)
class BallDistribution:
    counts: tuple[tuple[int, ...], ...]

    def __post_init__(self):
        a = tuple(tuple(row) for row in self.counts)
        object.__setattr__(self, "counts", a)
        if not a or not a[0]:
            raise ValueError("at least one child and one color required")
        n, k = len(a), len(a[0])
        if any(len(r) != k or any(type(v) is not int or v < 0 for v in r)
               or sum(r) != k for r in a):
            raise ValueError("each child must own exactly k balls")
        if any(sum(r[j] for r in a) != n for j in range(k)):
            raise ValueError("each color must occur exactly n times")

    @property
    def n(self):
        return len(self.counts)

    @property
    def k(self):
        return len(self.counts[0])

    def tokens(self):
        """Stable token IDs: child-major, then color-major, then occurrence."""
        return tuple((i, j) for i, row in enumerate(self.counts)
                     for j, count in enumerate(row) for _ in range(count))

    def to_dict(self):
        return {"type": "ball_distribution", "counts": [list(r) for r in self.counts]}

    def canonical_key(self):
        a = self.counts if self.k <= self.n else tuple(zip(*self.counts))
        return min(tuple(sorted(tuple(row[j] for j in p) for row in a))
                   for p in permutations(range(len(a[0]))))


@dataclass(frozen=True)
class BallSolution:
    swaps: tuple[tuple[int, int], ...]

    def to_dict(self):
        return {"swaps": [list(p) for p in self.swaps]}

    def verify(self, distribution: BallDistribution) -> bool:
        tokens = distribution.tokens()
        colors = [c for _, c in tokens]
        used = set()
        for u, v in self.swaps:
            if not (0 <= u < len(tokens) and 0 <= v < len(tokens)) or u == v:
                return False
            if u in used or v in used or tokens[u][0] == tokens[v][0]:
                return False
            used.update((u, v))
            colors[u], colors[v] = colors[v], colors[u]
        return all(len(set(colors[i:i + distribution.k])) == distribution.k
                   for i in range(0, len(tokens), distribution.k))


def solve_balls(distribution: BallDistribution) -> BallSolution | None:
    """Exact cover of original tokens and destination (child, color) slots.

    Each candidate is either a token staying put or a pair of tokens swapping.
    A cover of all 2*n*k columns is equivalent to a valid simultaneous exchange.
    """
    tokens = distribution.tokens()
    m = len(tokens)
    k = distribution.k
    rows = []
    actions = []

    def slot(child, color):
        return 1 << (m + child * k + color)

    for u, (i, c) in enumerate(tokens):
        rows.append((1 << u) | slot(i, c))
        actions.append(None)
        for v in range(u + 1, m):
            j, d = tokens[v]
            if i != j and c != d:
                rows.append((1 << u) | (1 << v) | slot(i, d) | slot(j, c))
                actions.append((u, v))
    cover = exact_cover(2 * m, rows)
    if cover is None:
        return None
    solution = BallSolution(tuple(actions[i] for i in cover if actions[i] is not None))
    if not solution.verify(distribution):
        raise AssertionError("invalid exact cover witness")
    return solution


def _bounded_compositions(total, caps):
    if len(caps) == 1:
        if 0 <= total <= caps[0]:
            yield (total,)
        return
    lo = max(0, total - sum(caps[1:]))
    hi = min(total, caps[0])
    for x in range(lo, hi + 1):
        for tail in _bounded_compositions(total - x, caps[1:]):
            yield (x, *tail)


@dataclass(frozen=True)
class BallSpace:
    children: int
    colors: int
    up_to_permutation: bool = False

    def __post_init__(self):
        if min(self.children, self.colors) < 1:
            raise ValueError("children and colors must be positive")

    def objects(self):
        def generate(prefix, remaining):
            if len(prefix) == self.children:
                if not any(remaining):
                    yield BallDistribution(prefix)
                return
            for row in _bounded_compositions(self.colors, remaining):
                yield from generate((*prefix, row),
                                    tuple(c - x for c, x in zip(remaining, row)))

        seen = set()
        for a in generate((), (self.children,) * self.colors):
            if self.up_to_permutation:
                key = a.canonical_key()
                if key in seen:
                    continue
                seen.add(key)
            yield a

    def measure(self, a: BallDistribution):
        return (a.n + a.k,)

    def reductions(self, a: BallDistribution):
        # Deleting a rainbow child or a color held once by every child
        # preserves both margins. The search retests the smaller instance.
        if a.n > 1:
            for i, row in enumerate(a.counts):
                if all(v == 1 for v in row):
                    yield BallDistribution(a.counts[:i] + a.counts[i+1:])
        if a.k > 1:
            for j in range(a.k):
                if all(row[j] == 1 for row in a.counts):
                    yield BallDistribution(tuple(r[:j] + r[j+1:] for r in a.counts))
