"""The reference world and boundary cases for atomic evaluation."""

from dataclasses import FrozenInstanceError

import pytest

from semantics.model import (
    ArityError,
    InvalidModelError,
    Model,
    UnknownEntityError,
    UnknownPredicateError,
)


@pytest.fixture
def world():
    return Model(
        domain={"Alice", "Bob", "Emma"},
        unary={"Student": {"Alice", "Bob"}, "Teacher": {"Emma"}, "Sleeps": set()},
        binary={"Admires": {("Alice", "Emma")}},
    )


@pytest.mark.parametrize(
    "query, expected",
    [
        (("Student", "Alice"), True),
        (("Teacher", "Bob"), False),
        (("Admires", "Alice", "Emma"), True),
        (("Admires", "Emma", "Alice"), False),
        (("Sleeps", "Bob"), False),
        (("Teacher", "Emma"), True),
        (("Student", "Emma"), False),
        (("Student", "Bob"), True),
    ],
)
def test_truth_in_reference_world(world, query, expected):
    assert world.evaluate(*query) is expected


def test_undefined_predicate_is_an_error(world):
    with pytest.raises(UnknownPredicateError, match="Dances"):
        world.evaluate("Dances", "Alice")


def test_defined_empty_predicate_is_false():
    model = Model({"Alice"}, {"Dances": set()}, {})
    assert model.evaluate("Dances", "Alice") is False


def test_empty_binary_relation():
    model = Model({"Alice"}, {}, {"Admires": set()})
    assert model.evaluate("Admires", "Alice", "Alice") is False


def test_self_relation():
    model = Model({"Bob"}, {}, {"Admires": {("Bob", "Bob")}})
    assert model.evaluate("Admires", "Bob", "Bob") is True


@pytest.mark.parametrize(
    "query",
    [
        ("Student",),
        ("Student", "Alice", "Emma"),
        ("Admires", "Alice"),
        ("Admires", "Alice", "Bob", "Emma"),
    ],
)
def test_wrong_arity(world, query):
    with pytest.raises(ArityError):
        world.evaluate(*query)


@pytest.mark.parametrize(
    "query",
    [
        ("Student", "Zoe"),
        ("Admires", "Zoe", "Alice"),
        ("Admires", "Bob", "Zoe"),
    ],
)
def test_unknown_entity(world, query):
    with pytest.raises(UnknownEntityError, match="Zoe"):
        world.evaluate(*query)


def test_predicate_lookup_precedes_entity_lookup(world):
    with pytest.raises(UnknownPredicateError):
        world.evaluate("Dances", "Zoe")


@pytest.mark.parametrize(
    "domain, unary, binary",
    [
        (set(), {}, {}),
        ({" "}, {}, {}),
        ("Alice", {}, {}),
        ({"Alice"}, {"": set()}, {}),
        ({"Alice"}, {"Student": {"Bob"}}, {}),
        ({"Alice"}, {}, {"Admires": {("Alice", "Bob")}}),
        ({"Alice"}, {}, {"Admires": {("Bob", "Alice")}}),
        ({"Alice"}, {}, {"Admires": {("Alice",)}}),
        ({"Alice"}, {}, {"Admires": {("Alice", "Alice", "Alice")}}),
        ({"A", "B"}, {}, {"Admires": {"AB"}}),
        ({"Alice"}, {"Student": "Alice"}, {}),
        ({"Alice"}, {"P": set()}, {"P": set()}),
    ],
)
def test_reject_invalid_model(domain, unary, binary):
    with pytest.raises(InvalidModelError):
        Model(domain, unary, binary)


def test_mutating_input_does_not_change_validated_model():
    domain = {"Alice"}
    students = {"Alice"}
    unary = {"Student": students}
    pairs = {("Alice", "Alice")}
    model = Model(domain, unary, {"Admires": pairs})
    domain.clear()
    students.clear()
    unary.clear()
    pairs.clear()
    assert model.evaluate("Student", "Alice") is True
    assert model.evaluate("Admires", "Alice", "Alice") is True


def test_model_is_read_only(world):
    with pytest.raises(FrozenInstanceError):
        world.domain = set()
    with pytest.raises(TypeError):
        world.unary["Teacher"] = {"Alice"}
