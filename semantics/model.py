"""Finite models and the truth conditions of ground atomic formulas."""

from collections.abc import Mapping, Set
from dataclasses import dataclass
from types import MappingProxyType


class InvalidModelError(ValueError):
    """The proposed domain or interpretation is ill-formed."""


class UnknownPredicateError(LookupError):
    """The model has no interpretation for this predicate."""


class UnknownEntityError(LookupError):
    """An argument names an entity outside the domain."""


class ArityError(ValueError):
    """A predicate was given the wrong number of arguments."""


def _is_name(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _check_entity(entity: object, domain: Set[str], predicate: str) -> None:
    if not _is_name(entity) or entity not in domain:
        raise InvalidModelError(f"{predicate!r} refers to an invalid entity: {entity!r}")


@dataclass(frozen=True, slots=True)
class Model:
    """A nonempty domain with unary and binary predicate interpretations.

    Names denote themselves. Interpretations are copied and frozen so a
    caller cannot invalidate a model by modifying the original sets.
    """

    domain: Set[str]
    unary: Mapping[str, Set[str]]
    binary: Mapping[str, Set[tuple[str, str]]]

    def __post_init__(self) -> None:
        if not isinstance(self.domain, Set) or not self.domain:
            raise InvalidModelError("The domain must be a nonempty set.")
        if not all(_is_name(entity) for entity in self.domain):
            raise InvalidModelError("Entity names must be nonempty strings.")
        domain = frozenset(self.domain)

        for interpretation in (self.unary, self.binary):
            if not isinstance(interpretation, Mapping):
                raise InvalidModelError("Interpretations must be mappings.")
            for predicate, extension in interpretation.items():
                if not _is_name(predicate):
                    raise InvalidModelError("Predicate names must be nonempty strings.")
                if not isinstance(extension, Set):
                    raise InvalidModelError(f"{predicate!r} must denote a set.")

        overlap = self.unary.keys() & self.binary.keys()
        if overlap:
            raise InvalidModelError(f"Conflicting predicate arities: {sorted(overlap)}")

        unary = {}
        for predicate, members in self.unary.items():
            for entity in members:
                _check_entity(entity, domain, predicate)
            unary[predicate] = frozenset(members)

        binary = {}
        for predicate, relation in self.binary.items():
            for pair in relation:
                if not isinstance(pair, tuple) or len(pair) != 2:
                    raise InvalidModelError(f"{predicate!r} requires ordered pairs.")
                for entity in pair:
                    _check_entity(entity, domain, predicate)
            binary[predicate] = frozenset(relation)

        object.__setattr__(self, "domain", domain)
        object.__setattr__(self, "unary", MappingProxyType(unary))
        object.__setattr__(self, "binary", MappingProxyType(binary))

    def evaluate(self, predicate: str, *arguments: str) -> bool:
        """Evaluate P(a) or R(a,b). Invalid queries raise explicit errors."""
        if predicate in self.unary:
            arity = 1
        elif predicate in self.binary:
            arity = 2
        else:
            raise UnknownPredicateError(f"Undefined predicate: {predicate!r}")

        if len(arguments) != arity:
            raise ArityError(
                f"{predicate} expects {arity} argument(s), received {len(arguments)}."
            )
        for entity in arguments:
            if not _is_name(entity) or entity not in self.domain:
                raise UnknownEntityError(f"Entity outside the domain: {entity!r}")

        if arity == 1:
            return arguments[0] in self.unary[predicate]
        return (arguments[0], arguments[1]) in self.binary[predicate]
