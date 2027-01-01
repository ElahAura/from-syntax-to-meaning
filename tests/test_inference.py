from itertools import product

import pytest

from examples.inference_demo import main, reading_worlds
from semantics.composition import analyze
from semantics.inference import (
    Status,
    World,
    check_entailment,
    distinguish,
    enumerate_models,
)
from semantics.interpreter import UnboundVariableError, satisfies
from semantics.logic import And, Atom, Const, Exists, ForAll, Implies, Not, Var
from semantics.model import Model, UnknownPredicateError

x = Var("x")
student = Atom("Student", x)
sleeps = Atom("Sleeps", x)
every = ForAll(x, Implies(student, sleeps))
some = Exists(x, And(student, sleeps))
someone = Exists(x, student)
domain = {"Alice", "Bob"}


def classroom_models():
    return enumerate_models(domain, unary={"Student", "Sleeps"})


def test_empty_restrictor_countermodels():
    models = tuple(classroom_models())
    report = check_entailment([every], some, models)
    assert report.status is Status.COUNTERMODEL_FOUND
    assert (report.checked, report.premise_models, report.counterexamples) == (16, 9, 4)
    bad = [w for w in models if satisfies(w.model, every) and not satisfies(w.model, some)]
    assert [w for w in models if not w.model.unary["Student"]] == bad
    assert report.first_countermodel == bad[0]
    assert not report.vacuous_within_bound


def test_existence_premise():
    r = check_entailment([every, someone], some, classroom_models())
    assert r.status is Status.NO_COUNTERMODEL_WITHIN_BOUND
    assert (r.checked, r.premise_models, r.counterexamples) == (16, 5, 0)
    assert not r.vacuous_within_bound and r.first_countermodel is None


def test_inconsistent_premises_are_visible():
    result = check_entailment([every, Not(every)], some, classroom_models())
    assert result.vacuous_within_bound
    assert result.premise_models == result.counterexamples == 0
    assert result.status is Status.NO_COUNTERMODEL_WITHIN_BOUND


def test_no_premises():
    r = check_entailment([], someone, classroom_models())
    assert (r.checked, r.premise_models, r.counterexamples) == (16, 16, 4)


def test_all_directed_pairs_and_self_relations():
    models = list(enumerate_models(domain, binary=["R"]))
    all_pairs = set(product(domain, repeat=2))
    assert len(models) == 16
    assert len({w.identifier for w in models}) == 16
    assert len({w.model.binary["R"] for w in models}) == 16
    assert models[0].model.binary["R"] == set()
    assert models[-1].model.binary["R"] == all_pairs


def test_mixed_signature_and_limit():
    models = enumerate_models(domain, unary={"U"}, binary={"R"}, max_models=64)
    facts = {(w.model.unary["U"], w.model.binary["R"]) for w in models}
    assert len(facts) == 64
    with pytest.raises(ValueError, match="limit"):
        next(enumerate_models(domain, unary={"U"}, binary={"R"}, max_models=63))


def test_empty_signature_has_one_interpretation():
    (model,) = enumerate_models(domain)
    assert model.model.domain == domain
    assert not model.model.unary and not model.model.binary


def test_first_countermodel_uses_input_order():
    a, b = (r.formula for r in analyze("Every student reads a book.")[0].readings)
    worlds = reading_worlds()
    result = check_entailment([a], b, worlds)
    assert (result.checked, result.premise_models, result.counterexamples) == (16, 9, 2)
    assert result.first_countermodel.identifier == "W07"
    assert result.first_countermodel.model.binary["Reads"] == {
        ("Alice", "Atlas"),
        ("Bob", "Dune"),
    }
    assert check_entailment([a], b, reversed(worlds)).first_countermodel.identifier == "W10"
    reverse = check_entailment([b], a, worlds)
    assert (reverse.premise_models, reverse.counterexamples) == (7, 0)
    assert distinguish(a, b, worlds).counterexamples == 2


def test_finite_agreement_depends_on_search_space():
    each, shared = (r.formula for r in analyze("Every student reads a book")[0].readings)
    restricted = [w for w in reading_worlds() if w.identifier not in {"W07", "W10"}]
    result = distinguish(each, shared, restricted)
    assert result.status is Status.NO_COUNTERMODEL_WITHIN_BOUND
    assert result.checked == 14


def test_some_every_entailment_direction():
    subject, obj = (
        r.formula for r in analyze("Some student admires every teacher.")[0].readings
    )
    teachers = {"David", "Emma"}
    all_pairs = sorted(product(domain, teachers))
    worlds = []
    for i, flags in enumerate(product((False, True), repeat=4)):
        relation = {pair for flag, pair in zip(flags, all_pairs, strict=True) if flag}
        model = Model(
            domain | teachers, {"Student": domain, "Teacher": teachers}, {"Admires": relation}
        )
        worlds.append(World(str(i), model))
    assert check_entailment([subject], obj, worlds).counterexamples == 0
    assert check_entailment([obj], subject, worlds).counterexamples == 2


@pytest.mark.parametrize(
    "kwargs",
    [
        {"domain": set()},
        {"domain": ["A", "A"]},
        {"domain": "A"},
        {"domain": domain, "unary": "Student"},
        {"domain": domain, "binary": [""]},
        {"domain": domain, "unary": ["R"], "binary": ["R"]},
        {"domain": domain, "max_models": 0},
        {"domain": domain, "max_models": False},
        {"domain": set("abcdef"), "binary": ["R"]},
    ],
)
def test_invalid_bound_or_signature(kwargs):
    with pytest.raises((ValueError, TypeError)):
        next(enumerate_models(**kwargs))


def test_duplicate_and_empty_world_lists():
    w = next(classroom_models())
    with pytest.raises(ValueError, match="Duplicate"):
        check_entailment([], every, [w, w])
    with pytest.raises(ValueError, match="at least one"):
        check_entailment([every], some, [])


def test_require_closed_formulas():
    with pytest.raises(UnboundVariableError):
        check_entailment([student], some, classroom_models())


def test_do_not_hide_invalid_queries():
    bad = Atom("Unknown", Const("Alice"))
    with pytest.raises(UnknownPredicateError):
        check_entailment([some], bad, [next(classroom_models())])
    with pytest.raises(UnknownPredicateError):
        check_entailment([some, bad], every, [next(classroom_models())])


def test_cli(capsys):
    main()
    text = capsys.readouterr().out
    assert "W07 | premises [True], conclusion False" in text
    assert "countermodels 4" in text
    assert "with a student | NO_COUNTERMODEL_WITHIN_BOUND" in text
