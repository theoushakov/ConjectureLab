"""Small simple undirected graphs backed by an integer edge mask."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, permutations, product


def edge_pairs(n: int):
    return combinations(range(n), 2)


@dataclass(frozen=True)
class Graph:
    n: int
    mask: int = 0

    def __post_init__(self):
        if self.n < 1 or not 0 <= self.mask < (1 << (self.n * (self.n - 1) // 2)):
            raise ValueError("invalid graph order or edge mask")

    @classmethod
    def from_edges(cls, n: int, edges):
        positions = {e: i for i, e in enumerate(edge_pairs(n))}
        mask = 0
        for u, v in edges:
            if u == v or tuple(sorted((u, v))) not in positions:
                raise ValueError("invalid edge")
            mask |= 1 << positions[tuple(sorted((u, v)))]
        return cls(n, mask)

    def edges(self) -> tuple[tuple[int, int], ...]:
        return tuple(e for i, e in enumerate(edge_pairs(self.n)) if self.mask >> i & 1)

    def adjacency(self) -> tuple[int, ...]:
        adj = [0] * self.n
        for u, v in self.edges():
            adj[u] |= 1 << v
            adj[v] |= 1 << u
        return tuple(adj)

    def degrees(self) -> tuple[int, ...]:
        return tuple(a.bit_count() for a in self.adjacency())

    def max_degree(self) -> int:
        return max(self.degrees())

    def connected(self) -> bool:
        adj = self.adjacency()
        seen = frontier = 1
        while frontier:
            u = (frontier & -frontier).bit_length() - 1
            frontier ^= 1 << u
            new = adj[u] & ~seen
            seen |= new
            frontier |= new
        return seen == (1 << self.n) - 1

    def triangle_free(self) -> bool:
        adj = self.adjacency()
        return all(not (adj[u] & adj[v]) for u, v in self.edges())

    def chromatic_number(self) -> int:
        """Exact DSATUR branching, trying color counts from 1 upward."""
        adj = self.adjacency()
        degrees = self.degrees()
        colors = [-1] * self.n

        def feasible(k: int, remaining: int, used: int) -> bool:
            if not remaining:
                return True
            candidates = []
            for v in range(self.n):
                if remaining >> v & 1:
                    forbidden = {colors[u] for u in range(self.n)
                                 if adj[v] >> u & 1 and colors[u] >= 0}
                    candidates.append((len(forbidden), degrees[v], v, forbidden))
            _, _, v, forbidden = max(candidates, key=lambda x: x[:3])
            for c in range(min(k, used + 1)):
                if c not in forbidden:
                    colors[v] = c
                    if feasible(k, remaining ^ (1 << v), max(used, c + 1)):
                        colors[v] = -1
                        return True
                    colors[v] = -1
            return False

        for k in range(1, self.n + 1):
            if feasible(k, (1 << self.n) - 1, 0):
                return k
        raise AssertionError("every graph is n-colorable")

    def canonical_key(self) -> int:
        """Exact isomorphism key via degree ordering and within-class permutations."""
        adj = self.adjacency()
        degrees = self.degrees()
        groups = [tuple(v for v, d in enumerate(degrees) if d == degree)
                  for degree in sorted(set(degrees))]
        best = self.mask if len(groups) == 1 else None
        for blocks in product(*(permutations(g) for g in groups)):
            order = tuple(v for block in blocks for v in block)
            mask = sum(((adj[order[u]] >> order[v]) & 1) << i
                       for i, (u, v) in enumerate(edge_pairs(self.n)))
            if best is None or mask < best:
                best = mask
        assert best is not None
        return best

    def to_dict(self):
        return {"type": "graph", "vertices": self.n,
                "edges": [list(e) for e in self.edges()]}


@dataclass(frozen=True)
class GraphSpace:
    vertices: int
    connected: bool = False
    up_to_isomorphism: bool = False

    def __post_init__(self):
        if self.vertices < 1:
            raise ValueError("vertices must be positive")

    def objects(self):
        seen = set()
        for mask in range(1 << (self.vertices * (self.vertices - 1) // 2)):
            g = Graph(self.vertices, mask)
            if self.connected and not g.connected():
                continue
            if self.up_to_isomorphism:
                key = g.canonical_key()
                if key in seen:
                    continue
                seen.add(key)
            yield g

    def measure(self, g: Graph):
        return (g.n, g.mask.bit_count())

    def reductions(self, g: Graph):
        if g.n > 1:
            for v in range(g.n):
                h = Graph.from_edges(g.n - 1, ((u - (u > v), w - (w > v))
                                     for u, w in g.edges() if v not in (u, w)))
                if not self.connected or h.connected():
                    yield h
        for i in range(g.n * (g.n - 1) // 2):
            if g.mask >> i & 1:
                h = Graph(g.n, g.mask ^ (1 << i))
                if not self.connected or h.connected():
                    yield h
