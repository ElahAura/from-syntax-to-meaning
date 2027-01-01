"""Exhaustive search over an explicit finite collection of interpretations."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from enum import StrEnum
from itertools import product

from .interpreter import UnboundVariableError, satisfies
from .logic import Formula, Iff, free_variables
from .model import Model


@dataclass(frozen=True, slots=True)
class World:
    identifier: str
    model: Model

    def __post_init__(self):
        if not isinstance(self.identifier, str) or not self.identifier.strip():
            raise ValueError("A world needs a nonempty identifier.")
        if not isinstance(self.model, Model):
            raise TypeError("A world needs a finite Model.")


class Status(StrEnum):
    COUNTERMODEL_FOUND = "COUNTERMODEL_FOUND"
    NO_COUNTERMODEL_WITHIN_BOUND = "NO_COUNTERMODEL_WITHIN_BOUND"


@dataclass(frozen=True, slots=True)
class SearchResult:
    checked: int
    premise_models: int
    counterexamples: int
    first_countermodel: World | None

    @property
    def status(self) -> Status:
        if self.counterexamples:
            return Status.COUNTERMODEL_FOUND
        return Status.NO_COUNTERMODEL_WITHIN_BOUND

    @property
    def vacuous_within_bound(self) -> bool:
        """No supplied model made all premises true together."""
        return self.premise_models == 0


def _names(values: Iterable[str]) -> tuple[str, ...]:
    if isinstance(values, str):
        raise TypeError("Pass a collection of names, not a single string.")
    names = tuple(values)
    if any(not isinstance(name, str) or not name.strip() for name in names):
        raise ValueError("Names must be nonempty strings.")
    if len(names) != len(set(names)):
        raise ValueError("Names must be unique within each collection.")
    return tuple(sorted(names))


def enumerate_models(
    domain: Iterable[str],
    *,
    unary: Iterable[str] = (),
    binary: Iterable[str] = (),
    max_models: int = 65_536,
) -> Iterator[World]:
    """Vary every fact on a fixed named domain, including all self-pairs.

    For n entities, u unary and b binary predicates there are 2**(u*n+b*n*n)
    interpretations. Reject an oversized search before producing any world.
    """
    entities, one, two = _names(domain), _names(unary), _names(binary)
    if not entities:
        raise ValueError("The domain must be nonempty.")
    if set(one) & set(two):
        raise ValueError("A predicate cannot have two arities.")
    if type(max_models) is not int or max_models < 1:
        raise ValueError("max_models must be a positive integer.")
    n = len(entities)
    width = n * len(one) + n * n * len(two)
    if width >= max_models.bit_length():
        raise ValueError(f"2^{width} models exceed the limit of {max_models}.")
    pairs = tuple(product(entities, repeat=2)) if two else ()
    for number in range(1 << width):
        bits = iter((number >> i) & 1 for i in range(width))
        unary_ext = {p: {entity for entity in entities if next(bits)} for p in one}
        binary_ext = {p: {pair for pair in pairs if next(bits)} for p in two}
        yield World(f"M{number + 1:04d}", Model(set(entities), unary_ext, binary_ext))


def check_entailment(
    premises: Iterable[Formula], conclusion: Formula, worlds: Iterable[World]
) -> SearchResult:
    """Count countermodels and retain the first witness in input order."""
    premises = tuple(premises)
    for formula in (*premises, conclusion):
        unbound = free_variables(formula)
        if unbound:
            raise UnboundVariableError(f"Expected a closed formula, found {sorted(unbound)}.")
    seen = set()
    premise_models = failures = 0
    first = None
    for world in worlds:
        if world.identifier in seen:
            raise ValueError(f"Duplicate world ID: {world.identifier}")
        seen.add(world.identifier)
        # Evaluate every formula. A false premise must not mask a vocabulary error.
        truths = [satisfies(world.model, p) for p in premises]
        result = satisfies(world.model, conclusion)
        if all(truths):
            premise_models += 1
            if not result:
                failures += 1
                if first is None:
                    first = world
    if not seen:
        raise ValueError("Supply at least one world.")
    return SearchResult(len(seen), premise_models, failures, first)


def distinguish(left: Formula, right: Formula, worlds: Iterable[World]) -> SearchResult:
    """Find disagreements by looking for countermodels to the biconditional."""
    return check_entailment((), Iff(left, right), worlds)
