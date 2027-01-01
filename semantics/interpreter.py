"""Satisfaction of first-order formulas in a finite model."""

from collections.abc import Mapping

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
    Var,
    free_variables,
)
from .model import ArityError, Model, UnknownEntityError, UnknownPredicateError


class UnboundVariableError(LookupError):
    """At least one free variable has no value in the assignment."""


def _check_entity(model: Model, entity: str) -> None:
    if not isinstance(entity, str) or entity not in model.domain:
        raise UnknownEntityError(f"Entity outside the domain: {entity!r}")


def _validate(model: Model, formula: Formula) -> None:
    """Check every branch before any Boolean short-circuit can hide an error."""
    match formula:
        case Atom(predicate, terms):
            if predicate in model.unary:
                arity = 1
            elif predicate in model.binary:
                arity = 2
            else:
                raise UnknownPredicateError(f"Undefined predicate: {predicate!r}")
            if len(terms) != arity:
                raise ArityError(
                    f"{predicate} expects {arity} argument(s), received {len(terms)}."
                )
            for term in terms:
                if isinstance(term, Const):
                    _check_entity(model, term.name)
        case Equals(left, right):
            for term in (left, right):
                if isinstance(term, Const):
                    _check_entity(model, term.name)
        case Not(body) | ForAll(_, body) | Exists(_, body):
            _validate(model, body)
        case And(left, right) | Or(left, right) | Implies(left, right) | Iff(left, right):
            _validate(model, left)
            _validate(model, right)
        case _:
            raise TypeError("Expected a formula.")


def _resolve(term: Term, env: Mapping[str, str]) -> str:
    return env[term.name] if isinstance(term, Var) else term.name


def _eval(model: Model, formula: Formula, env: dict[str, str]) -> bool:
    """Evaluate an already checked formula under the current bindings."""
    match formula:
        case Atom(predicate, terms):
            return model.evaluate(predicate, *(_resolve(t, env) for t in terms))
        case Equals(left, right):
            return _resolve(left, env) == _resolve(right, env)
        case Not(body):
            return not _eval(model, body, env)
        case And(left, right):
            return _eval(model, left, env) and _eval(model, right, env)
        case Or(left, right):
            return _eval(model, left, env) or _eval(model, right, env)
        case Implies(left, right):
            return not _eval(model, left, env) or _eval(model, right, env)
        case Iff(left, right):
            return _eval(model, left, env) == _eval(model, right, env)
        case ForAll(variable, body) | Exists(variable, body):
            combine = all if isinstance(formula, ForAll) else any
            # Each candidate gets a local binding. An outer x remains intact.
            return combine(
                _eval(model, body, env | {variable.name: entity}) for entity in model.domain
            )
        case _:
            raise TypeError("Expected a formula.")


def satisfies(
    model: Model,
    formula: Formula,
    assignment: Mapping[str, str] | None = None,
) -> bool:
    """Evaluate a formula. Supply a name-to-entity assignment for free variables."""
    env = {} if assignment is None else dict(assignment)
    for name, entity in env.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Assignment keys must be nonempty variable names.")
        _check_entity(model, entity)

    _validate(model, formula)
    missing = free_variables(formula) - env.keys()
    if missing:
        raise UnboundVariableError(f"Missing assignment for {', '.join(sorted(missing))}")
    return _eval(model, formula, env)
