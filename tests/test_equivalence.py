import pytest

from examples.inference_demo import reading_worlds
from semantics.composition import Reading, analyze
from semantics.equivalence import Rule, alpha_key, equivalence_rule, group_readings
from semantics.inference import distinguish, enumerate_models
from semantics.logic import (
    And,
    Atom,
    Const,
    Equals,
    Exists,
    ForAll,
    Iff,
    Implies,
    Not,
    Or,
    Var,
)

x, y, u, v = map(Var, "xyuv")


def test_binder_depth_and_shadowing():
    assert alpha_key(ForAll(x, Exists(x, Atom("P", x)))) == alpha_key(
        ForAll(u, Exists(v, Atom("P", v)))
    )
    assert alpha_key(ForAll(x, Exists(x, Atom("P", x)))) != alpha_key(
        ForAll(u, Exists(v, Atom("P", u)))
    )


def test_free_variables_constants_and_argument_order_remain_distinct():
    assert alpha_key(Atom("P", Const("x"))) != alpha_key(Atom("P", x))
    assert alpha_key(Atom("P", x)) != alpha_key(Atom("P", y))
    assert alpha_key(Exists(x, Equals(x, y))) != alpha_key(Exists(y, Equals(y, y)))
    assert alpha_key(Exists(x, Exists(y, Atom("R", x, y)))) != alpha_key(
        Exists(u, Exists(v, Atom("R", v, u)))
    )


def test_renaming_nested_connectives():
    def formula(a):
        p, q = Atom("P", a), Atom("Q", a)
        return Exists(a, Iff(Implies(p, q), Or(Not(p), q)))

    assert equivalence_rule(formula(x), formula(u)) is Rule.ALPHA


@pytest.mark.parametrize(
    "sentence,rule",
    [
        ("A student reads a book.", Rule.EXISTENTIAL),
        ("Some student admires a teacher.", Rule.EXISTENTIAL),
        ("Every student reads every book.", Rule.UNIVERSAL),
        ("Every student admires every teacher.", Rule.UNIVERSAL),
    ],
)
def test_safely_group_both_orders_without_losing_derivations(sentence, rule):
    readings = analyze(sentence)[0].readings
    (group,) = group_readings(readings)
    assert group.members == readings
    assert group.representative is readings[0]
    alternative, reason = group.alternatives[0]
    assert reason is rule and alternative is readings[1]
    assert alternative.steps != group.representative.steps
    assert equivalence_rule(alternative.formula, group.representative.formula) is rule


@pytest.mark.parametrize(
    "sentence",
    [
        "Every student reads a book.",
        "Some student admires every teacher.",
        "No student reads a book.",
        "A student reads no book.",
    ],
)
def test_do_not_exchange_mixed_or_negated_quantifiers(sentence):
    readings = analyze(sentence)[0].readings
    assert len(group_readings(readings)) == 2


def test_renamed_exchange_preserves_relation_positions():
    first = Exists(x, And(Atom("A", x), Exists(y, And(Atom("B", y), Atom("R", x, y)))))

    def reversed_scope(a, b):
        return Exists(v, And(Atom("B", v), Exists(u, And(Atom("A", u), Atom("R", a, b)))))

    assert equivalence_rule(first, reversed_scope(u, v)) is Rule.EXISTENTIAL
    assert equivalence_rule(first, reversed_scope(v, u)) is None


def test_dependent_restriction_cannot_escape_binder():
    source = Exists(x, And(Atom("P", x), Exists(y, And(Atom("R", x, y), Atom("Q", y)))))
    unsafe = Exists(y, And(Atom("R", x, y), Exists(x, And(Atom("P", x), Atom("Q", y)))))
    assert equivalence_rule(source, unsafe) is None
    with pytest.raises(ValueError, match="closed"):
        group_readings([Reading("open", unsafe, ())])


def test_equivalent_forms_outside_rule_set_remain_ungrouped():
    p = Exists(x, Atom("P", x))
    q = Not(Not(p))
    assert equivalence_rule(p, q) is None
    assert distinguish(p, q, enumerate_models({"a", "b"}, unary={"P"})).counterexamples == 0


def test_exchange_matches_all_two_entity_interpretations_including_empty_extensions():
    worlds = tuple(enumerate_models({"A", "B"}, unary={"Student", "Book"}, binary={"Reads"}))
    assert len(worlds) == 256
    for sentence in ("A student reads a book.", "Every student reads every book."):
        a, b = (r.formula for r in analyze(sentence)[0].readings)
        assert distinguish(a, b, worlds).counterexamples == 0


def test_w07_and_w10_are_retained_as_disagreements():
    readings = analyze("Every student reads a book.")[0].readings
    assert len(group_readings(readings)) == 2
    a, b = (r.formula for r in readings)
    assert distinguish(a, b, reading_worlds()).counterexamples == 2
