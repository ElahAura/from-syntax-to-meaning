"""Immutable first-order terms and formulas. Build these directly in Python."""

from __future__ import annotations

from dataclasses import dataclass


def _check_name(name: str) -> None:
    if not isinstance(name, str) or not name.strip():
        raise ValueError("A logical symbol must have a nonempty string name.")


@dataclass(frozen=True, slots=True)
class Var:
    name: str

    def __post_init__(self) -> None:
        _check_name(self.name)


@dataclass(frozen=True, slots=True)
class Const:
    name: str

    def __post_init__(self) -> None:
        _check_name(self.name)


type Term = Var | Const


@dataclass(frozen=True, slots=True, init=False)
class Atom:
    predicate: str
    terms: tuple[Term, ...]

    def __init__(self, predicate: str, *terms: Term) -> None:
        _check_name(predicate)
        if not all(isinstance(t, (Var, Const)) for t in terms):
            raise TypeError("Use Var or Const for each argument.")
        object.__setattr__(self, "predicate", predicate)
        object.__setattr__(self, "terms", terms)


@dataclass(frozen=True, slots=True)
class Equals:
    left: Term
    right: Term

    def __post_init__(self) -> None:
        if not all(isinstance(t, (Var, Const)) for t in (self.left, self.right)):
            raise TypeError("Equality compares two terms.")


@dataclass(frozen=True, slots=True)
class Not:
    body: Formula

    def __post_init__(self) -> None:
        _check_formula(self.body)


@dataclass(frozen=True, slots=True)
class _Binary:
    left: Formula
    right: Formula

    def __post_init__(self) -> None:
        _check_formula(self.left)
        _check_formula(self.right)


class And(_Binary):
    __slots__ = ()


class Or(_Binary):
    __slots__ = ()


class Implies(_Binary):
    __slots__ = ()


class Iff(_Binary):
    __slots__ = ()


@dataclass(frozen=True, slots=True)
class _Quantifier:
    variable: Var
    body: Formula

    def __post_init__(self) -> None:
        if not isinstance(self.variable, Var):
            raise TypeError("A quantifier must bind a Var.")
        _check_formula(self.body)


class ForAll(_Quantifier):
    __slots__ = ()


class Exists(_Quantifier):
    __slots__ = ()


type Formula = Atom | Equals | Not | And | Or | Implies | Iff | ForAll | Exists


def _check_formula(value: object) -> None:
    if not isinstance(value, (Atom, Equals, Not, And, Or, Implies, Iff, ForAll, Exists)):
        raise TypeError(f"Expected a formula, got {type(value).__name__}.")


def free_variables(formula: Formula) -> frozenset[str]:
    """Return names whose values must come from an external assignment."""
    match formula:
        case Atom(_, terms):
            return frozenset(t.name for t in terms if isinstance(t, Var))
        case Equals(left, right):
            return frozenset(t.name for t in (left, right) if isinstance(t, Var))
        case Not(body):
            return free_variables(body)
        case _Binary(left, right):
            return free_variables(left) | free_variables(right)
        case _Quantifier(variable, body):
            return free_variables(body) - {variable.name}
        case _:
            raise TypeError("Expected a formula.")


def format_formula(formula: Formula) -> str:
    """Render scope explicitly. Constant names appear in quotes."""

    def show(term: Term) -> str:
        return term.name if isinstance(term, Var) else repr(term.name)

    match formula:
        case Atom(predicate, terms):
            return f"{predicate}({', '.join(map(show, terms))})"
        case Equals(left, right):
            return f"({show(left)} = {show(right)})"
        case Not(body):
            return f"¬{format_formula(body)}"
        case _Binary(left, right):
            op = {And: "∧", Or: "∨", Implies: "→", Iff: "↔"}[type(formula)]
            return f"({format_formula(left)} {op} {format_formula(right)})"
        case _Quantifier(variable, body):
            symbol = "∀" if isinstance(formula, ForAll) else "∃"
            return f"{symbol}{variable.name}.{format_formula(body)}"
        case _:
            raise TypeError("Expected a formula.")
