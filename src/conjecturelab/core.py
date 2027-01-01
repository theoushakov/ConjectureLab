"""Generic, deterministic finite-space search and local reduction."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Callable, Generic, Iterable, Protocol, TypeVar

T = TypeVar("T")


class Space(Protocol[T]):
    """Implement enumeration, a strictly ordered measure, and reductions."""

    def objects(self) -> Iterable[T]: ...
    def reductions(self, obj: T) -> Iterable[T]: ...
    def measure(self, obj: T) -> tuple[int, ...]: ...


class Status(str, Enum):
    FOUND = "found"
    EXHAUSTED = "exhausted"
    BUDGET = "budget"


@dataclass(frozen=True)
class SearchResult(Generic[T]):
    status: Status
    examined: int
    checked: int
    original: T | None = None
    counterexample: T | None = None
    reduction_checks: int = 0


def minimize(space: Space[T], obj: T, conjecture: Callable[[T], bool],
             *, admissible: Callable[[T], bool] = lambda _: True
             ) -> tuple[T, int]:
    """First-improvement descent to a local minimum under the given reductions.

    The starting object must be admissible and violate the conjecture.
    The returned count includes validation of the starting conjecture.
    """
    if not admissible(obj) or conjecture(obj):
        raise ValueError("starting object must be an admissible counterexample")
    checks = 1
    while True:
        current = space.measure(obj)
        for candidate in space.reductions(obj):
            if space.measure(candidate) >= current or not admissible(candidate):
                continue
            checks += 1
            if not conjecture(candidate):
                obj = candidate
                break
        else:
            return obj, checks


def search(space: Space[T], conjecture: Callable[[T], bool], *,
           admissible: Callable[[T], bool] = lambda _: True,
           max_objects: int | None = None,
           minimize_result: bool = True) -> SearchResult[T]:
    """Check all objects (or representatives) until a violation or a budget.

    The budget counts enumerated objects, including rejected ones. Reduction
    checks are separate. Predicate exceptions deliberately propagate.
    """
    if max_objects is not None and max_objects < 0:
        raise ValueError("max_objects must be nonnegative")
    examined = checked = 0
    for obj in space.objects():
        if max_objects is not None and examined >= max_objects:
            return SearchResult(Status.BUDGET, examined, checked)
        examined += 1
        if not admissible(obj):
            continue
        checked += 1
        if not conjecture(obj):
            reduced, checks = (minimize(space, obj, conjecture, admissible=admissible)
                               if minimize_result else (obj, 0))
            return SearchResult(Status.FOUND, examined, checked, obj, reduced, checks)
    return SearchResult(Status.EXHAUSTED, examined, checked)
