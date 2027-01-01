"""From a parse tree through typed functional application to closed logical forms."""

from __future__ import annotations

from dataclasses import dataclass

from . import logic as fol
from .calculus import (
    DETERMINER,
    PROPERTY,
    QUANTIFIER,
    RELATION,
    Arrow,
    E,
    Lambda,
    SemanticTypeError,
    Symbol,
    T,
    Term,
    Variable,
    apply,
    free,
    normalize,
    render,
    unpack,
)
from .parser import Tree, parse

EVERY = Symbol("∀", QUANTIFIER)
SOME = Symbol("∃", QUANTIFIER)
NEG = Symbol("¬", Arrow(T, T))
CONJ = Symbol("∧", Arrow(T, Arrow(T, T)))
IMP = Symbol("→", Arrow(T, Arrow(T, T)))


def _determiner(word: str, witness: Variable) -> Term:
    restrictor, scope = Variable("P", PROPERTY), Variable("Q", PROPERTY)
    condition = apply(
        IMP if word == "every" else CONJ,
        apply(restrictor, witness),
        apply(scope, witness),
    )
    quantifier = EVERY if word == "every" else SOME
    result = apply(quantifier, Lambda(witness, condition))
    if word == "no":
        result = apply(NEG, result)
    return Lambda(restrictor, Lambda(scope, result))


def _lexical(tree: Tree) -> Term:
    word = tree.word
    match tree.category:
        case "Name":
            return Symbol(word.title(), E)
        case "N" | "IV":
            return Symbol(word.title(), PROPERTY)
        case "Det":
            # Binder spelling only affects how the derivation is displayed.
            return _determiner(word, Variable("x" if tree.item.start == 0 else "y"))
        case "TV" | "P":
            # The object combines first. The relation still takes (subject, object).
            x, y = Variable("x"), Variable("y")
            return Lambda(y, Lambda(x, apply(Symbol(word.title(), RELATION), x, y)))
        case _:
            raise SemanticTypeError(f"Missing lexical rule for {tree.rule}.")


def _entity(term: Term) -> fol.Term:
    if isinstance(term, Variable) and term.type == E:
        return fol.Var(term.name)
    if isinstance(term, Symbol) and term.type == E:
        return fol.Const(term.name)
    raise SemanticTypeError("Expected an entity in the logical form.")


def _lower(term: Term) -> fol.Formula:
    """Translate a normalized expression in this fragment into Phase 2 nodes."""
    head, args = unpack(term)
    match head, args:
        case Symbol(), (Lambda(var, body),) if head in (EVERY, SOME):
            cls = fol.ForAll if head == EVERY else fol.Exists
            return cls(fol.Var(var.name), _lower(body))
        case Symbol(), (a, b) if head in (CONJ, IMP):
            cls = fol.And if head == CONJ else fol.Implies
            return cls(_lower(a), _lower(b))
        case Symbol(), (arg,) if head == NEG:
            return fol.Not(_lower(arg))
        case Symbol(), _ if head.type in (PROPERTY, RELATION):
            return fol.Atom(head.name, *map(_entity, args))
        case _:
            raise SemanticTypeError(f"Cannot lower {render(term)} to a formula.")


def to_formula(term: Term) -> fol.Formula:
    if term.type != T or free(term):
        raise SemanticTypeError("A sentence must have type t and no free variables.")
    formula = _lower(normalize(term))
    if fol.free_variables(formula):
        raise SemanticTypeError("Lowering left a free variable.")
    return formula


@dataclass(frozen=True, slots=True)
class Step:
    rule: str
    term: Term

    def __str__(self) -> str:
        return f"{self.rule}   [{self.term.type}]   {render(self.term)}"


@dataclass(frozen=True, slots=True)
class Reading:
    scope: str
    formula: fol.Formula
    steps: tuple[Step, ...]


@dataclass(frozen=True, slots=True)
class Analysis:
    tree: Tree
    readings: tuple[Reading, ...]


EXPECTED = {
    "S": (T,),
    "NP": (E, QUANTIFIER),
    "Name": (E,),
    "N": (PROPERTY,),
    "Det": (DETERMINER,),
    "IV": (PROPERTY,),
    "TV": (RELATION,),
    "VP": (PROPERTY,),
    "P": (RELATION,),
    "PP": (PROPERTY,),
}


def _combine(tree: Tree, children: tuple[Term, ...]) -> Term:
    """Ordinary composition, including local scope for a quantified object."""
    if not children:
        return _lexical(tree)
    if len(children) == 1:
        return children[0]
    left, right = children
    cats = tuple(c.category for c in tree.children)
    match tree.category, cats:
        case "S", ("NP", "VP"):
            return apply(right, left) if left.type == E else apply(left, right)
        case ("NP", ("Det", "N")) | ("PP", ("P", "Name")):
            return apply(left, right)
        case "VP", ("TV", "NP"):
            if right.type == E:
                return apply(left, right)
            subject, obj = Variable("s"), Variable("o")
            return Lambda(subject, apply(right, Lambda(obj, apply(left, obj, subject))))
        case ("N", ("N", "PP")) | ("VP", ("VP", "PP")):
            # In this grammar a VP-attached near-phrase locates the subject.
            z = Variable("z")
            return Lambda(z, apply(CONJ, apply(left, z), apply(right, z)))
        case _:
            raise SemanticTypeError(f"No semantic rule for {tree.rule}.")


def _record(tree: Tree, term: Term, steps: list[Step], note: str = "") -> Term:
    result = normalize(term)
    if result.type not in EXPECTED[tree.category]:
        raise SemanticTypeError(f"{tree.rule} produced type {result.type}.")
    steps.append(Step(f"{tree.item} {tree.rule}{note}", result))
    return result


def _ordinary(tree: Tree, steps: list[Step]) -> Term:
    children = tuple(_ordinary(child, steps) for child in tree.children)
    return _record(tree, _combine(tree, children), steps)


def _quantified(np: Tree) -> bool:
    return np.category == "NP" and tuple(c.category for c in np.children) == ("Det", "N")


def _stored(tree: Tree) -> tuple[Reading, ...]:
    """Store both quantified arguments in a direct transitive clause."""
    np, vp = tree.children
    tv, obj_np = vp.children
    steps = []
    subject = _ordinary(np, steps)
    verb = _ordinary(tv, steps)
    obj = _ordinary(obj_np, steps)
    s, o = Variable("s"), Variable("o")
    predicate = _record(vp, apply(verb, o), steps, " (store object as o)")
    core = _record(tree, apply(predicate, s), steps, " (store subject as s)")

    orders = (
        ("surface", ((o, obj), (s, subject))),
        ("inverse", ((s, subject), (o, obj))),
    )
    readings = []
    for label, order in orders:
        trace, body = steps.copy(), core
        for variable, quantifier in order:
            body = normalize(apply(quantifier, Lambda(variable, body)))
            trace.append(Step(f"Retrieve {variable.name}", body))
        readings.append(Reading(label, to_formula(body), tuple(trace)))
    return tuple(readings)


def compose(tree: Tree) -> Analysis:
    if tree.category != "S" or len(tree.children) != 2:
        raise SemanticTypeError("Composition requires a complete sentence tree.")
    subject, vp = tree.children
    direct = tuple(c.category for c in vp.children) == ("TV", "NP")
    if direct and _quantified(subject) and _quantified(vp.children[1]):
        return Analysis(tree, _stored(tree))
    steps = []
    result = _ordinary(tree, steps)
    return Analysis(tree, (Reading("surface", to_formula(result), tuple(steps)),))


def analyze(sentence: str) -> tuple[Analysis, ...]:
    """Preserve the distinction between multiple trees and multiple scopes."""
    return tuple(compose(tree) for tree in parse(sentence).trees())
