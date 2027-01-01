from itertools import product

import pytest

from examples.parse_demo import classroom
from examples.scope_demo import input_pairs, load_rows, reading_model, readings
from semantics.calculus import T, free
from semantics.composition import analyze
from semantics.interpreter import satisfies
from semantics.logic import Atom, Const, free_variables
from semantics.model import Model, UnknownPredicateError
from semantics.parser import UnknownWordError

SENTENCE = "Every student reads a book."
ROWS = load_rows()


def one(sentence):
    (analysis,) = analyze(sentence)
    return analysis.readings


def values(sentence, model):
    return tuple(satisfies(model, r.formula) for r in one(sentence))


def test_word_order_distinguishes_roles():
    (reading,) = one("Alice admires Emma")
    assert reading.formula == Atom("Admires", Const("Alice"), Const("Emma"))
    assert values("Alice admires Emma", classroom()) == (True,)
    assert values("Emma admires Alice", classroom()) == (False,)


def test_derivation_for_every_student_admires_emma():
    (reading,) = one("Every student admires Emma.")
    assert [str(s.term.type) for s in reading.steps] == [
        "(e → t) → (e → t) → t",
        "e → t",
        "(e → t) → t",
        "e → e → t",
        "e",
        "e",
        "e → t",
        "t",
    ]
    assert not free(reading.steps[-1].term)
    assert not free_variables(reading.formula)


@pytest.mark.parametrize(
    "sentence, expected",
    [
        ("Bob sleeps", True),
        ("Alice sleeps", False),
        ("No student sleeps", False),
        ("No teacher sleeps", True),
        ("Some student smiles", True),
        ("Every student admires Emma", False),
        ("A student admires Emma", True),
        ("Emma sees David", True),
        ("Alice reads a book", True),
        ("Alice reads every book", False),
        ("Alice reads no book", False),
        ("Every student near Bob smiles", True),
        ("Every student near Alice smiles", False),
        ("Alice smiles near Bob", True),
    ],
)
def test_controlled_sentences(sentence, expected):
    assert values(sentence, classroom()) == (expected,)


def test_unknown_word_unknown_predicate_and_false():
    with pytest.raises(UnknownWordError):
        analyze("Alice dances.")
    with pytest.raises(UnknownPredicateError):
        values("Alice sleeps", Model({"Alice"}, {}, {}))
    assert values("Alice sleeps", Model({"Alice"}, {"Sleeps": set()}, {})) == (False,)


def test_two_orders_match_handwritten_forms():
    surface, inverse = one(SENTENCE)
    assert (surface.scope, inverse.scope) == ("surface", "inverse")
    assert surface.formula == readings()["each"]
    assert inverse.formula == readings()["shared"]
    assert [s.rule for s in surface.steps[-2:]] == ["Retrieve o", "Retrieve s"]
    assert [s.rule for s in inverse.steps[-2:]] == ["Retrieve s", "Retrieve o"]


@pytest.mark.parametrize("row", ROWS, ids=[row["world_id"] for row in ROWS])
def test_english_to_truth_in_each_world(row):
    world = reading_model(input_pairs(row))
    each, shared = values(SENTENCE, world)
    assert each is (row["gold_each"] == "1")
    assert shared is (row["gold_shared"] == "1")
    assert (each != shared) is (row["distinguishes_scope"] == "1")
    for sentence, column in [
        ("Every student reads every book.", "gold_all_pairs"),
        ("A student reads a book.", "gold_any_pair"),
    ]:
        truth = row[column] == "1"
        assert values(sentence, world) == (truth, truth)


def test_alternate_sentence_reverses_direction_of_contrast():
    # Each teacher is admired but neither student admires both teachers.
    assert values("Some student admires every teacher.", classroom()) == (False, True)


def test_vacuous_antecedent_no_books():
    model = Model({"Emma"}, {"Student": set(), "Book": set()}, {"Reads": set()})
    assert values(SENTENCE, model) == (True, False)


def test_pp_attachment_changes_truth_value():
    analyses = analyze("Alice sees a student near Bob.")
    assert len(analyses) == 2
    by_attachment = {}
    for a in analyses:
        (reading,) = a.readings
        by_attachment[a.tree.children[1].rule] = satisfies(classroom(), reading.formula)
    assert by_attachment == {"VP → TV NP": False, "VP → VP PP": True}


def test_all_determiner_combinations_produce_closed_truth_terms():
    for left, right in product(("every", "some", "a", "no"), repeat=2):
        result = one(f"{left} student admires {right} teacher")
        assert len(result) == 2
        for reading in result:
            assert reading.steps[-1].term.type == T
            assert not free(reading.steps[-1].term)
            assert not free_variables(reading.formula)


def test_all_quantifier_pairs_against_independent_set_definitions():
    def quantify(word, domain, condition):
        matching = {entity for entity in domain if condition(entity)}
        if word == "every":
            return matching == domain
        if word == "no":
            return not matching
        return bool(matching)

    students, books = {"Alice", "Bob"}, {"Atlas", "Dune"}

    def reference(left, right, pairs):
        return (
            quantify(
                left, students, lambda s: quantify(right, books, lambda b: (s, b) in pairs)
            ),
            quantify(
                right, books, lambda b: quantify(left, students, lambda s: (s, b) in pairs)
            ),
        )

    for left, right in product(("every", "some", "a", "no"), repeat=2):
        surface, inverse = one(f"{left} student reads {right} book")
        for row in ROWS:
            pairs = input_pairs(row)
            world = reading_model(pairs)
            expected_surface, expected_inverse = reference(left, right, pairs)
            assert satisfies(world, surface.formula) is expected_surface, (left, right, row)
            assert satisfies(world, inverse.formula) is expected_inverse, (left, right, row)
