"""Exact-cover backend boundary. Optional C++20 acceleration is transparent."""
from __future__ import annotations

try:
    from ._native import exact_cover64 as _native_cover
except ImportError:
    _native_cover = None


def exact_cover_python(columns: int, rows: list[int]) -> list[int] | None:
    """Return indices of disjoint row masks covering all columns, or None."""
    full = (1 << columns) - 1
    by_column = [[] for _ in range(columns)]
    for i, mask in enumerate(rows):
        if not 0 < mask <= full:
            raise ValueError("invalid exact-cover row")
        while mask:
            bit = mask & -mask
            by_column[bit.bit_length() - 1].append(i)
            mask ^= bit
    failed = set()

    def visit(remaining):
        if not remaining:
            return []
        if remaining in failed:
            return None
        best = None
        bits = remaining
        while bits:
            bit = bits & -bits
            choices = [i for i in by_column[bit.bit_length() - 1]
                       if rows[i] & remaining == rows[i]]
            if not choices:
                failed.add(remaining)
                return None
            if best is None or len(choices) < len(best):
                best = choices
            bits ^= bit
        for i in best:
            tail = visit(remaining ^ rows[i])
            if tail is not None:
                return [i, *tail]
        failed.add(remaining)
        return None

    return visit(full)


def exact_cover(columns: int, rows: list[int]) -> list[int] | None:
    if not isinstance(columns, int) or columns < 0:
        raise ValueError("column count must be nonnegative")
    if any(not isinstance(r, int) or not 0 < r < (1 << columns) for r in rows):
        raise ValueError("invalid exact-cover row")
    if _native_cover is not None and columns <= 64:
        return _native_cover(columns, rows)
    return exact_cover_python(columns, rows)
