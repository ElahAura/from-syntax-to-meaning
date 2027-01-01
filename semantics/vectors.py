"""Truth vectors on an ordered finite space of explicitly weighted worlds."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from math import inf, log2

from .inference import World
from .interpreter import satisfies
from .logic import Formula


class AlignmentError(ValueError):
    """Two vectors do not refer to the same weighted models in the same order."""


class UndefinedConditionalError(ZeroDivisionError):
    """The conditioning event has zero probability."""


@dataclass(frozen=True, slots=True, init=False)
class MeaningSpace:
    worlds: tuple[World, ...]
    weights: tuple[Fraction, ...]

    def __init__(
        self, worlds: Iterable[World], weights: Mapping[str, int | Fraction] | None = None
    ):
        worlds = tuple(worlds)
        if not worlds or not all(isinstance(w, World) for w in worlds):
            raise ValueError("Provide a nonempty sequence of World objects.")
        ids = tuple(w.identifier for w in worlds)
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate world ID.")
        if weights is None:
            weights = dict.fromkeys(ids, 1)
        if set(weights) != set(ids):
            raise ValueError("Weight keys must match the world IDs exactly.")
        raw = tuple(weights[k] for k in ids)
        if any(type(w) not in (int, Fraction) or w < 0 for w in raw):
            raise ValueError("Weights must be nonnegative integers or fractions.")
        total = sum(raw, Fraction())
        if not total:
            raise ValueError("At least one weight must be positive.")
        object.__setattr__(self, "worlds", worlds)
        object.__setattr__(self, "weights", tuple(w / total for w in raw))

    @property
    def ids(self) -> tuple[str, ...]:
        return tuple(w.identifier for w in self.worlds)

    def vector(self, formula: Formula) -> MeaningVector:
        """Evaluate a closed formula independently in each model."""
        return MeaningVector(self, tuple(satisfies(w.model, formula) for w in self.worlds))


@dataclass(frozen=True, slots=True)
class MeaningVector:
    space: MeaningSpace
    values: tuple[bool, ...]

    def __post_init__(self):
        values = tuple(self.values)
        if len(values) != len(self.space.worlds) or any(type(x) is not bool for x in values):
            raise ValueError("Provide one Boolean per world.")
        object.__setattr__(self, "values", values)

    @property
    def bits(self) -> str:
        return "".join("1" if v else "0" for v in self.values)

    @property
    def true_ids(self) -> tuple[str, ...]:
        return tuple(k for k, v in zip(self.space.ids, self.values, strict=True) if v)

    def __bool__(self):
        raise TypeError("Use &, | and ~ for vector logic, or inspect .values.")

    def _pairs(self, other: MeaningVector):
        if not isinstance(other, MeaningVector) or self.space != other.space:
            raise AlignmentError("World IDs, order, models and weights must agree.")
        return zip(self.values, other.values, strict=True)

    def __invert__(self) -> MeaningVector:
        return MeaningVector(self.space, tuple(not v for v in self.values))

    def __and__(self, other: MeaningVector) -> MeaningVector:
        return MeaningVector(self.space, tuple(a and b for a, b in self._pairs(other)))

    def __or__(self, other: MeaningVector) -> MeaningVector:
        return MeaningVector(self.space, tuple(a or b for a, b in self._pairs(other)))

    def implies(self, other: MeaningVector) -> MeaningVector:
        return ~self | other

    def iff(self, other: MeaningVector) -> MeaningVector:
        return MeaningVector(self.space, tuple(a == b for a, b in self._pairs(other)))

    def probability(self, given: MeaningVector | None = None) -> Fraction:
        """Return P(self) or P(self | given), keeping rational arithmetic exact."""
        if given is not None:
            joint = self & given
            denominator = given.probability()
            if not denominator:
                raise UndefinedConditionalError("The evidence has zero probability.")
            return joint.probability() / denominator
        weights = zip(self.space.weights, self.values, strict=True)
        return sum((weight for weight, value in weights if value), Fraction())

    def surprisal(self, given: MeaningVector | None = None) -> float:
        """Self-information in bits. An impossible event has infinite surprisal."""
        p = self.probability(given)
        return log2(p.denominator) - log2(p.numerator) if p else inf
