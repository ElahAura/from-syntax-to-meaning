"""Group derivations by explicit equivalence rules, without discarding traces."""

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from .composition import Reading
from .logic import (
    And,
    Atom,
    Const,
    Equals,
    Exists,
    ForAll,
    Formula,
    Iff,
    Implies,
    Not,
    Or,
    Term,
    free_variables,
)


class Rule(StrEnum):
    ALPHA = "alpha equivalence"
    EXISTENTIAL = "independent existential exchange"
    UNIVERSAL = "independent universal exchange"


def _term_key(term: Term, scope: tuple[str, ...]) -> tuple:
    if isinstance(term, Const):
        return ("constant", term.name)
    if term.name in scope:
        return ("bound", scope.index(term.name))
    return ("free", term.name)


def alpha_key(formula: Formula, scope: tuple[str, ...] = ()) -> tuple:
    """Record the nearest binder's depth while preserving each argument position."""
    match formula:
        case Atom(name, args):
            return (Atom, name, tuple(_term_key(a, scope) for a in args))
        case Equals(left, right):
            return (Equals, _term_key(left, scope), _term_key(right, scope))
        case Not(body):
            return (Not, alpha_key(body, scope))
        case And(a, b) | Or(a, b) | Implies(a, b) | Iff(a, b):
            return (type(formula), alpha_key(a, scope), alpha_key(b, scope))
        case Exists(var, body) | ForAll(var, body):
            return (type(formula), alpha_key(body, (var.name,) + scope))
        case _:
            raise TypeError("Expected a first-order formula.")


def _exchange(formula: Formula) -> tuple[Formula, Rule] | None:
    match formula:
        case Exists(x, And(a, Exists(y, And(b, body)))):
            quant, link, rule = Exists, And, Rule.EXISTENTIAL
        case ForAll(x, Implies(a, ForAll(y, Implies(b, body)))):
            quant, link, rule = ForAll, Implies, Rule.UNIVERSAL
        case _:
            return None
    # Only independent restrictions can be moved across each other's binders.
    if x == y or free_variables(a) - {x.name} or free_variables(b) - {y.name}:
        return None
    swapped = quant(y, link(b, quant(x, link(a, body))))
    return swapped, rule


def equivalence_rule(left: Formula, right: Formula) -> Rule | None:
    """Return a justification, or None if these rules do not settle the question."""
    if alpha_key(left) == alpha_key(right):
        return Rule.ALPHA
    for source, target in ((left, right), (right, left)):
        exchanged = _exchange(source)
        if exchanged and alpha_key(exchanged[0]) == alpha_key(target):
            return exchanged[1]
    return None


@dataclass(frozen=True, slots=True)
class ReadingGroup:
    representative: Reading
    alternatives: tuple[tuple[Reading, Rule], ...]

    @property
    def members(self) -> tuple[Reading, ...]:
        return (self.representative, *(reading for reading, _ in self.alternatives))


def group_readings(readings: Iterable[Reading]) -> tuple[ReadingGroup, ...]:
    """Retain both derivations and the rule licensing each merge."""
    groups: list[ReadingGroup] = []
    for reading in readings:
        if free_variables(reading.formula):
            raise ValueError("Grouping requires closed readings.")
        for index, group in enumerate(groups):
            rule = equivalence_rule(group.representative.formula, reading.formula)
            if rule is not None:
                alternatives = (*group.alternatives, (reading, rule))
                groups[index] = ReadingGroup(group.representative, alternatives)
                break
        else:
            groups.append(ReadingGroup(reading, ()))
    return tuple(groups)
