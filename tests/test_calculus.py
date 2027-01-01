import pytest

from semantics.calculus import (
    PROPERTY,
    RELATION,
    Arrow,
    E,
    Lambda,
    SemanticTypeError,
    Symbol,
    T,
    Variable,
    alpha_equivalent,
    apply,
    free,
    normalize,
    render,
    substitute,
)
from semantics.composition import to_formula
from semantics.logic import Atom, Const

x, y, z = Variable("x"), Variable("y"), Variable("z")
admires = Symbol("Admires", RELATION)
smiles = Symbol("Smiles", PROPERTY)
bob = Symbol("Bob", E)


def test_object_first_composition_preserves_argument_order():
    verb = Lambda(y, Lambda(x, apply(admires, x, y)))
    vp = normalize(apply(verb, bob))
    assert verb.type == RELATION
    assert vp.type == PROPERTY
    assert render(vp) == "λx.Admires(x, Bob)"
    clause = apply(vp, Symbol("Alice", E))
    assert clause.type == T
    assert to_formula(clause) == Atom("Admires", Const("Alice"), Const("Bob"))


def test_capture_avoidance():
    term = apply(Lambda(x, Lambda(y, apply(admires, x, y))), y)
    result = normalize(term)
    assert result.type == term.type
    assert free(result) == {y}
    assert alpha_equivalent(result, Lambda(z, apply(admires, y, z)))
    assert not alpha_equivalent(result, Lambda(y, apply(admires, y, y)))


def test_fresh_name_avoids_inner_binder():
    y1 = Variable("y1")
    body = Lambda(y, Lambda(y1, apply(admires, x, y)))
    result = substitute(body, x, y)
    assert result.parameter.name not in {"y", "y1"}
    assert alpha_equivalent(result, Lambda(z, Lambda(y1, apply(admires, y, z))))


def test_substitution_respects_shadowing():
    body = Lambda(x, apply(smiles, x))
    assert substitute(body, x, bob) == body


def test_shadowing_and_free_names():
    assert alpha_equivalent(Lambda(x, Lambda(x, x)), Lambda(y, Lambda(z, z)))
    assert not alpha_equivalent(Lambda(x, Lambda(x, x)), Lambda(y, Lambda(z, y)))
    assert not alpha_equivalent(Lambda(x, y), Lambda(x, z))
    assert not alpha_equivalent(Lambda(x, x), Lambda(Variable("p", T), Variable("p", T)))


def test_higher_order_reduction():
    p = Variable("P", PROPERTY)
    quantifier = Lambda(p, apply(p, bob))
    assert str(quantifier.type) == "(e → t) → t"
    result = normalize(apply(quantifier, Lambda(x, apply(smiles, x))))
    assert normalize(result) == result
    assert to_formula(result) == Atom("Smiles", Const("Bob"))


@pytest.mark.parametrize(
    "build",
    [
        lambda: apply(bob, x),
        lambda: apply(smiles, smiles),
        lambda: apply(admires, bob, smiles),
        lambda: Lambda(bob, x),
        lambda: substitute(x, x, smiles),
        lambda: to_formula(x),
        lambda: to_formula(apply(smiles, x)),
        lambda: to_formula(Symbol("UnknownOperator", T)),
    ],
)
def test_ill_typed_or_open_sentence(build):
    with pytest.raises(SemanticTypeError):
        build()


def test_arrow_parentheses():
    assert str(Arrow(RELATION, T)) == "(e → e → t) → t"
