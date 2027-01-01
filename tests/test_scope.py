"""Reference values were fixed before the interpreter was implemented."""

import pytest

from examples.scope_demo import input_pairs, load_rows, reading_model, readings
from semantics.interpreter import satisfies
from semantics.logic import And, Atom, Exists, ForAll, Implies, Var, free_variables

ROWS = load_rows()
FORMULAS = readings()


@pytest.mark.parametrize("row", ROWS, ids=[r["world_id"] for r in ROWS])
@pytest.mark.parametrize("label", ["each", "shared", "all_pairs", "any_pair"])
def test_truth_against_reference(row, label):
    model = reading_model(input_pairs(row))
    formula = FORMULAS[label]
    assert not free_variables(formula)
    assert satisfies(model, formula) is (row[f"gold_{label}"] == "1")


def test_diagnostic_worlds():
    observed = []
    for row in ROWS:
        model = reading_model(input_pairs(row))
        distinct = satisfies(model, FORMULAS["each"]) != satisfies(model, FORMULAS["shared"])
        assert distinct is (row["distinguishes_scope"] == "1")
        if distinct:
            observed.append(row["world_id"])
    assert observed == ["W07", "W10"]


def test_add_one_reading_fact():
    before, after = input_pairs(ROWS[6]), input_pairs(ROWS[7])
    assert before == {("Alice", "Atlas"), ("Bob", "Dune")}
    assert after == before | {("Bob", "Atlas")}
    for pairs, shared in [(before, False), (after, True)]:
        model = reading_model(pairs)
        assert satisfies(model, FORMULAS["each"])
        assert satisfies(model, FORMULAS["shared"]) is shared


def test_consistent_variable_renaming():
    a, b = Var("reader"), Var("title")
    renamed = ForAll(
        a,
        Implies(
            Atom("Student", a),
            Exists(b, And(Atom("Book", b), Atom("Reads", a, b))),
        ),
    )
    for row in ROWS:
        model = reading_model(input_pairs(row))
        assert satisfies(model, renamed) == satisfies(model, FORMULAS["each"])
