"""Generalized quantifiers on sets and finite monotonicity diagnostics."""

from collections.abc import Iterator
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from itertools import combinations
from typing import Literal


def quantify(word: str, restrictor: AbstractSet[str], scope: AbstractSet[str]) -> bool:
    """Interpret Q(A,B), with strict majority for finite 'most'."""
    if not isinstance(restrictor, AbstractSet) or not isinstance(scope, AbstractSet):
        raise TypeError("Both arguments must be sets of entities.")
    match word:
        case "every":
            return restrictor <= scope
        case "some" | "a":
            return not restrictor.isdisjoint(scope)
        case "no":
            return restrictor.isdisjoint(scope)
        case "most":
            return 2 * len(restrictor & scope) > len(restrictor)
        case _:
            raise ValueError(f"Unsupported determiner: {word!r}")


type Position = Literal["restrictor", "scope"]


@dataclass(frozen=True, slots=True)
class Change:
    smaller: frozenset[str]
    larger: frozenset[str]
    fixed: frozenset[str]
    before: bool
    after: bool


@dataclass(frozen=True, slots=True)
class Profile:
    word: str
    position: Position
    checked: int
    upward_failure: Change | None
    downward_failure: Change | None

    @property
    def direction(self) -> str:
        if self.upward_failure is None and self.downward_failure is None:
            return "both"
        if self.upward_failure is None:
            return "upward"
        if self.downward_failure is None:
            return "downward"
        return "neither"


def _subsets(domain: AbstractSet[str]) -> Iterator[frozenset[str]]:
    items = sorted(domain)
    for size in range(len(items) + 1):
        for subset in combinations(items, size):
            yield frozenset(subset)


def monotonicity(
    word: str, domain: AbstractSet[str], position: Position, *, max_checks: int = 100_000
) -> Profile:
    """Check every smaller ⊆ larger with every fixed set in the other position."""
    if not isinstance(domain, AbstractSet) or not domain:
        raise ValueError("Provide a nonempty finite domain as a set.")
    if position not in ("restrictor", "scope"):
        raise ValueError("Choose 'restrictor' or 'scope'.")
    if type(max_checks) is not int or max_checks < 1:
        raise ValueError("max_checks must be a positive integer.")
    if 6 ** len(domain) > max_checks:
        raise ValueError(f"6^{len(domain)} comparisons exceed the limit of {max_checks}.")

    def truth(varying, fixed):
        if position == "restrictor":
            return quantify(word, varying, fixed)
        return quantify(word, fixed, varying)

    sets = tuple(_subsets(domain))
    upward = downward = None
    checked = 0
    for larger in sets:
        for smaller in _subsets(larger):
            for fixed in sets:
                before, after = truth(smaller, fixed), truth(larger, fixed)
                checked += 1
                if before and not after and upward is None:
                    upward = Change(smaller, larger, fixed, before, after)
                if after and not before and downward is None:
                    downward = Change(smaller, larger, fixed, before, after)
    return Profile(word, position, checked, upward, downward)
