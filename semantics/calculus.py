"""Simply typed lambda terms, capture-avoiding substitution and beta reduction."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from itertools import count


class Base(Enum):
    ENTITY = "e"
    TRUTH = "t"

    def __str__(self) -> str:
        return self.value


E, T = Base.ENTITY, Base.TRUTH


@dataclass(frozen=True, slots=True)
class Arrow:
    domain: Type
    codomain: Type

    def __str__(self) -> str:
        left = f"({self.domain})" if isinstance(self.domain, Arrow) else str(self.domain)
        return f"{left} → {self.codomain}"


type Type = Base | Arrow
PROPERTY = Arrow(E, T)
RELATION = Arrow(E, PROPERTY)
QUANTIFIER = Arrow(PROPERTY, T)
DETERMINER = Arrow(PROPERTY, QUANTIFIER)


class SemanticTypeError(TypeError):
    """Ill-typed semantic expression or composition rule."""


@dataclass(frozen=True, slots=True)
class Variable:
    name: str
    type: Type = E


@dataclass(frozen=True, slots=True)
class Symbol:
    name: str
    type: Type


@dataclass(frozen=True, slots=True)
class Lambda:
    parameter: Variable
    body: Term

    def __post_init__(self):
        if not isinstance(self.parameter, Variable):
            raise SemanticTypeError("Lambda requires a variable binder.")

    @property
    def type(self) -> Arrow:
        return Arrow(self.parameter.type, self.body.type)


@dataclass(frozen=True, slots=True)
class Apply:
    function: Term
    argument: Term
    type: Type = field(init=False)

    def __post_init__(self):
        signature = self.function.type
        if not isinstance(signature, Arrow) or signature.domain != self.argument.type:
            raise SemanticTypeError(f"Cannot apply {signature} to {self.argument.type}.")
        object.__setattr__(self, "type", signature.codomain)


type Term = Variable | Symbol | Lambda | Apply


def apply(function: Term, *arguments: Term) -> Term:
    for argument in arguments:
        function = Apply(function, argument)
    return function


def free(term: Term) -> frozenset[Variable]:
    match term:
        case Variable():
            return frozenset({term})
        case Symbol():
            return frozenset()
        case Lambda(binder, body):
            return free(body) - {binder}
        case Apply(fn, arg):
            return free(fn) | free(arg)
        case _:
            raise SemanticTypeError("Expected a lambda term.")


def _names(term: Term) -> set[str]:
    match term:
        case Variable(name) | Symbol(name):
            return {name}
        case Lambda(binder, body):
            return {binder.name} | _names(body)
        case Apply(fn, arg):
            return _names(fn) | _names(arg)
        case _:
            raise SemanticTypeError("Expected a lambda term.")


def substitute(term: Term, target: Variable, value: Term) -> Term:
    """Replace only free occurrences. Rename any binder that would capture value."""
    if not isinstance(target, Variable) or target.type != value.type:
        raise SemanticTypeError("Substitution requires a variable of the same type.")
    if target not in free(term):
        return term
    match term:
        case Variable():
            return value
        case Apply(fn, arg):
            return Apply(substitute(fn, target, value), substitute(arg, target, value))
        case Lambda(binder, body):
            if binder in free(value):
                used = _names(term) | _names(value) | {target.name}
                names = (f"{binder.name}{i}" for i in count(1))
                fresh = Variable(next(n for n in names if n not in used), binder.type)
                body = substitute(body, binder, fresh)
                binder = fresh
            return Lambda(binder, substitute(body, target, value))
        case _:
            raise SemanticTypeError("Unexpected free occurrence.")


def normalize(term: Term) -> Term:
    """Beta-normalize a well-typed expression, also reducing under lambdas."""
    match term:
        case Apply(fn, arg):
            fn = normalize(fn)
            if isinstance(fn, Lambda):
                return normalize(substitute(fn.body, fn.parameter, arg))
            return Apply(fn, normalize(arg))
        case Lambda(binder, body):
            return Lambda(binder, normalize(body))
        case Variable() | Symbol():
            return term
        case _:
            raise SemanticTypeError("Expected a lambda term.")


def alpha_equivalent(left: Term, right: Term) -> bool:
    """Use binding depth for bound variables, names and types for free ones."""

    def key(term, scope=()):
        match term:
            case Variable():
                if term in scope:
                    return ("bound", scope.index(term))
                return ("free", term)
            case Symbol():
                return ("symbol", term)
            case Lambda(binder, body):
                return ("lambda", binder.type, key(body, (binder,) + scope))
            case Apply(fn, arg):
                return ("apply", key(fn, scope), key(arg, scope))
            case _:
                raise SemanticTypeError("Expected a lambda term.")

    return key(left) == key(right)


def unpack(term: Term) -> tuple[Term, tuple[Term, ...]]:
    """Split a left-associated application into its head and ordered arguments."""
    args = []
    while isinstance(term, Apply):
        args.append(term.argument)
        term = term.function
    return term, tuple(reversed(args))


def render(term: Term) -> str:
    match term:
        case Variable(name) | Symbol(name):
            return name
        case Lambda(binder, body):
            return f"λ{binder.name}.{render(body)}"
        case Apply():
            head, args = unpack(term)
            if isinstance(head, Symbol):
                if head.name in {"∀", "∃"} and len(args) == 1 and isinstance(args[0], Lambda):
                    return f"{head.name}{args[0].parameter.name}.{render(args[0].body)}"
                if head.name in {"∧", "→"} and len(args) == 2:
                    return f"({render(args[0])} {head.name} {render(args[1])})"
                if head.name == "¬" and len(args) == 1:
                    return f"¬{render(args[0])}"
            label = f"({render(head)})" if isinstance(head, Lambda) else render(head)
            return f"{label}({', '.join(map(render, args))})"
        case _:
            raise SemanticTypeError("Expected a lambda term.")
