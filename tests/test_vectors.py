from fractions import Fraction
from math import inf, log2

import pytest

from examples.inference_demo import reading_worlds
from examples.scope_demo import readings
from examples.vector_demo import teacher_worlds, vectors
from semantics.inference import World
from semantics.interpreter import UnboundVariableError
from semantics.logic import And, Atom, Iff, Implies, Not, Or, Var
from semantics.model import UnknownPredicateError
from semantics.vectors import (
    AlignmentError,
    MeaningSpace,
    MeaningVector,
    UndefinedConditionalError,
)

WORLDS = reading_worlds()
SPACE = MeaningSpace(WORLDS)
E, H = readings()["each"], readings()["shared"]


@pytest.mark.parametrize("scenario,prefix", [("books", "W"), ("teachers", "T")])
def test_vectors_match_hand_derived_predictions(scenario, prefix):
    each, shared, all_pairs = vectors(scenario)
    assert each.bits == "0000011101110111"
    assert shared.bits == "0000010100110111"
    assert all_pairs.bits == "0000000000000001"
    assert (each & ~shared).bits == "0000001001000000"
    assert (~each.iff(shared)).true_ids == (prefix + "07", prefix + "10")
    assert (shared & ~each).true_ids == ()
    assert (each & shared).probability() == Fraction(7, 16)
    assert (~(each | shared)).probability() == Fraction(7, 16)
    assert each.probability() == Fraction(9, 16)
    assert shared.probability(each) == Fraction(7, 9)
    assert each.probability(shared) == Fraction(1)
    assert all_pairs.probability(shared) == Fraction(1, 7)
    assert shared.probability(all_pairs) == 1
    assert shared.surprisal() == pytest.approx(log2(16 / 7))
    assert shared.surprisal(each) == pytest.approx(log2(9 / 7))
    assert shared.surprisal() - shared.surprisal(each) == pytest.approx(log2(16 / 9))
    assert each.surprisal(shared) == 0


def test_world_id_alignment_follows_the_interpretations():
    books, teachers = WORLDS, tuple(teacher_worlds())
    assert books[6].model.binary["Reads"] == {("Alice", "Atlas"), ("Bob", "Dune")}
    assert teachers[6].model.binary["Admires"] == {("Alice", "Emma"), ("Bob", "David")}
    assert teachers[9].model.binary["Admires"] == {("Alice", "David"), ("Bob", "Emma")}


def test_boolean_algebra_equals_direct_model_checking():
    e, h = SPACE.vector(E), SPACE.vector(H)
    assert (~e) == SPACE.vector(Not(E))
    assert (e & h) == SPACE.vector(And(E, H))
    assert (e | h) == SPACE.vector(Or(E, H))
    assert e.implies(h) == SPACE.vector(Implies(E, H))
    assert h.implies(e) == SPACE.vector(Implies(H, E))
    assert e.iff(h) == SPACE.vector(Iff(E, H))
    assert (e & ~h) == SPACE.vector(And(E, Not(H)))


def test_zero_and_undefined_are_different():
    e = SPACE.vector(E)
    empty = e & ~e
    assert empty.surprisal() == inf
    assert empty.probability(e) == 0
    with pytest.raises(UndefinedConditionalError):
        e.probability(empty)
    with pytest.raises(UndefinedConditionalError):
        empty.surprisal(empty)


def test_weights_keyed_by_id_and_normalized():
    weights = dict.fromkeys(SPACE.ids, 1)
    weights["W07"] = Fraction(3, 2)
    a, b = MeaningSpace(WORLDS, weights), MeaningSpace(reversed(WORLDS), weights)
    assert a.vector(H).probability() == Fraction(14, 33)
    assert a.vector(H).probability(a.vector(E)) == Fraction(14, 19)
    assert a.vector(H).probability(a.vector(E)) == b.vector(H).probability(b.vector(E))
    assert a.vector(E).bits == b.vector(E).bits[::-1]
    assert a.vector(H).surprisal(a.vector(E)) == b.vector(H).surprisal(b.vector(E))


def test_nonempty_evidence_can_have_zero_mass():
    weights = dict.fromkeys(SPACE.ids, 0)
    weights["W01"] = 1
    space = MeaningSpace(WORLDS, weights)
    assert len(space.vector(E).true_ids) == 9
    with pytest.raises(UndefinedConditionalError):
        space.vector(H).probability(space.vector(E))


@pytest.mark.parametrize(
    "other",
    [
        MeaningSpace(reversed(WORLDS)),
        MeaningSpace((World("W01", WORLDS[1].model), *WORLDS[1:])),
        MeaningSpace((World("T01", WORLDS[0].model), *WORLDS[1:])),
        MeaningSpace(WORLDS, {**dict.fromkeys(SPACE.ids, 1), "W10": 2}),
        MeaningSpace(WORLDS[1:]),
    ],
)
def test_reject_misalignment(other):
    e, h = SPACE.vector(E), other.vector(H)
    with pytest.raises(AlignmentError):
        _ = e & h
    with pytest.raises(AlignmentError):
        e.probability(h)
    with pytest.raises(AlignmentError):
        e.iff(h)


@pytest.mark.parametrize("bad", [-1, 0, 0.1, True, "1"])
def test_invalid_weights(bad):
    with pytest.raises(ValueError):
        MeaningSpace(WORLDS, dict.fromkeys(SPACE.ids, bad))


def test_invalid_spaces_and_vectors():
    with pytest.raises(ValueError):
        MeaningSpace([])
    with pytest.raises(ValueError):
        MeaningSpace([WORLDS[0], WORLDS[0]])
    with pytest.raises(ValueError):
        MeaningSpace(WORLDS, {"W01": 1})
    with pytest.raises(ValueError):
        MeaningVector(SPACE, (True,))
    with pytest.raises(ValueError):
        MeaningVector(SPACE, (1,) * 16)
    with pytest.raises(TypeError):
        bool(SPACE.vector(E))


def test_invalid_formulas_propagate():
    with pytest.raises(UnboundVariableError):
        SPACE.vector(Atom("Student", Var("x")))
    with pytest.raises(UnknownPredicateError):
        SPACE.vector(Atom("Dances"))
