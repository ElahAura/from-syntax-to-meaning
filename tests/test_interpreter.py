"""Checks for assignment, truth conditions, scope and error handling."""

from dataclasses import FrozenInstanceError
from itertools import product

import pytest
from semantics.model import ArityError, Model, UnknownEntityError, UnknownPredicateError

from semantics.interpreter import UnboundVariableError, satisfies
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
    format_formula,
    free_variables,
)

x, y = Var("x"), Var("y")
alice, bob, emma = Const("Alice"), Const("Bob"), Const("Emma")
student = Atom("Student", x)
teacher = Atom("Teacher", x)
sleeps = Atom("Sleeps", x)
true_atom = Atom("Student", alice)
false_atom = Atom("Student", emma)


@pytest.fixture
def world():
    return Model(
        {"Alice", "Bob", "Emma"},
        {"Student": {"Alice", "Bob"}, "Teacher": {"Emma"}, "Sleeps": set()},
        {"Admires": {("Alice", "Emma")}},
    )


@pytest.mark.parametrize("p, q", list(product([False, True], repeat=2)))
def test_connectives(world, p, q):
    left = true_atom if p else false_atom
    right = true_atom if q else false_atom
    assert satisfies(world, Not(left)) is (not p)
    assert satisfies(world, And(left, right)) is (p and q)
    assert satisfies(world, Or(left, right)) is (p or q)
    assert satisfies(world, Implies(left, right)) is ((p, q) != (True, False))
    assert satisfies(world, Iff(left, right)) is (p == q)


def test_relation_uses_assignment_in_both_positions(world):
    predicate = Atom("Admires", x, y)
    assert satisfies(world, predicate, {"x": "Alice", "y": "Emma"})
    assert not satisfies(world, predicate, {"x": "Emma", "y": "Alice"})


def test_variable_and_constant_with_same_name(world):
    formula = Equals(Var("Alice"), alice)
    assert free_variables(formula) == {"Alice"}
    assert not satisfies(world, formula, {"Alice": "Bob"})
    assert satisfies(world, formula, {"Alice": "Alice"})


def test_binder_only_covers_its_body(world):
    formula = And(Exists(x, teacher), student)
    assignment = {"x": "Alice"}
    assert free_variables(formula) == {"x"}
    assert satisfies(world, formula, assignment)
    assert assignment == {"x": "Alice"}
    with pytest.raises(UnboundVariableError, match="x"):
        satisfies(world, formula)


def test_nested_shadowing_restores_outer_binding(world):
    inner = Exists(x, Equals(x, bob))
    formula = Exists(x, And(Equals(x, alice), And(inner, Equals(x, alice))))
    assert not free_variables(formula)
    assert satisfies(world, formula)


def test_assignment_unchanged_on_false_result(world):
    assignment = {"x": "Bob"}
    assert not satisfies(world, ForAll(x, student), assignment)
    assert assignment == {"x": "Bob"}


def test_nested_quantifiers(world):
    some_student_admires_emma = Exists(x, And(student, Atom("Admires", x, emma)))
    all_students_admire_emma = ForAll(x, Implies(student, Atom("Admires", x, emma)))
    assert satisfies(world, some_student_admires_emma)
    assert not satisfies(world, all_students_admire_emma)


def test_vacuous_truth():
    world = Model({"Emma"}, {"Student": set(), "Sleeps": set()}, {})
    assert satisfies(world, ForAll(x, Implies(student, sleeps)))
    assert not satisfies(world, Exists(x, And(student, sleeps)))


def test_empty_extension_and_negation(world):
    assert satisfies(world, ForAll(x, Not(sleeps)))
    assert not satisfies(world, Exists(x, sleeps))


@pytest.mark.parametrize("body", [teacher, sleeps, Or(student, teacher)])
def test_quantifier_duality(world, body):
    assert satisfies(world, ForAll(x, body)) == satisfies(world, Not(Exists(x, Not(body))))
    assert satisfies(world, Exists(x, body)) == satisfies(world, Not(ForAll(x, Not(body))))


def test_free_variables_in_nested_formulas():
    body = And(Atom("Admires", x, y), Not(Equals(y, alice)))
    assert free_variables(body) == {"x", "y"}
    assert free_variables(ForAll(x, body)) == {"y"}
    assert free_variables(ForAll(x, Exists(y, body))) == set()


def test_readable_formula():
    f = ForAll(x, Implies(student, Exists(y, Atom("Admires", x, y))))
    assert format_formula(f) == "∀x.(Student(x) → ∃y.Admires(x, y))"
    assert format_formula(Not(Equals(x, alice))) == "¬(x = 'Alice')"


@pytest.mark.parametrize(
    "invalid, error",
    [
        (Or(true_atom, Atom("Dances", alice)), UnknownPredicateError),
        (Implies(false_atom, Atom("Dances", alice)), UnknownPredicateError),
        (And(false_atom, Atom("Admires", alice)), ArityError),
        (Or(true_atom, student), UnboundVariableError),
        (Or(true_atom, Atom("Student", Const("Zoe"))), UnknownEntityError),
        (Or(true_atom, Equals(alice, Const("Zoe"))), UnknownEntityError),
    ],
)
def test_invalid_branch_is_not_silently_skipped(world, invalid, error):
    with pytest.raises(error):
        satisfies(world, invalid)


def test_out_of_domain_assignment(world):
    with pytest.raises(UnknownEntityError):
        satisfies(world, student, {"x": "Zoe"})


def test_formulas_are_immutable():
    formula = And(teacher, student)
    with pytest.raises(FrozenInstanceError):
        formula.left = sleeps


@pytest.mark.parametrize(
    "build, error",
    [
        (lambda: Var(" "), ValueError),
        (lambda: Const(""), ValueError),
        (lambda: Atom("", alice), ValueError),
        (lambda: Atom("Student", "Alice"), TypeError),
        (lambda: Equals(x, 1), TypeError),
        (lambda: And(student, y), TypeError),
        (lambda: Not(False), TypeError),
        (lambda: ForAll(alice, student), TypeError),
        (lambda: Exists(x, alice), TypeError),
    ],
)
def test_reject_malformed_logical_forms(build, error):
    with pytest.raises(error):
        build()
