from itertools import combinations, product

import pytest

from examples.quantifier_demo import main
from semantics.composition import analyze
from semantics.inference import enumerate_models
from semantics.interpreter import satisfies
from semantics.quantifiers import monotonicity, quantify

DOMAIN = {"Alice", "Bob", "Emma"}


@pytest.mark.parametrize(
    "word,left,right",
    [
        ("every", "downward", "upward"),
        ("some", "upward", "upward"),
        ("a", "upward", "upward"),
        ("no", "downward", "downward"),
        ("most", "neither", "upward"),
    ],
)
def test_profiles_and_replay_each_failure(word, left, right):
    for position, expected in [("restrictor", left), ("scope", right)]:
        report = monotonicity(word, DOMAIN, position)
        assert report.direction == expected
        assert report.checked == 6**3
        for failure, before, after in [
            (report.upward_failure, True, False),
            (report.downward_failure, False, True),
        ]:
            if failure is None:
                continue
            assert failure.smaller < failure.larger
            assert failure.before is before and failure.after is after
            for varying, truth in [(failure.smaller, before), (failure.larger, after)]:
                args = (
                    (varying, failure.fixed)
                    if position == "restrictor"
                    else (failure.fixed, varying)
                )
                assert quantify(word, *args) is truth


@pytest.mark.parametrize("word", ["a", "some", "every", "no", "most"])
def test_conservativity(word):
    subsets = [set(s) for n in range(4) for s in combinations(sorted(DOMAIN), n)]
    for a, b in product(subsets, repeat=2):
        assert quantify(word, a, b) is quantify(word, a, a & b)


@pytest.mark.parametrize("word", ["a", "some", "every", "no"])
def test_agreement_with_english_parser(word):
    formula = analyze(f"{word} student sleeps.")[0].readings[0].formula
    for world in enumerate_models(DOMAIN, unary={"Student", "Sleeps"}):
        a, b = world.model.unary["Student"], world.model.unary["Sleeps"]
        assert satisfies(world.model, formula) is quantify(word, a, b)


def test_majority_is_strict_and_conservative():
    smiling = {"Alice", "Bob", "David"}
    assert quantify("most", DOMAIN, smiling)
    assert not quantify("most", DOMAIN | {"Eva"}, smiling)
    assert not quantify("most", set(), smiling)
    assert not quantify("most", {"Alice", "Emma"}, smiling)
    assert quantify("most", DOMAIN, smiling) is quantify("most", DOMAIN, smiling - {"David"})


def test_invalid_inputs():
    with pytest.raises(ValueError):
        quantify("many", DOMAIN, DOMAIN)
    with pytest.raises(TypeError):
        quantify("every", "Alice", DOMAIN)
    with pytest.raises(ValueError):
        monotonicity("every", set(), "scope")
    with pytest.raises(ValueError):
        monotonicity("every", DOMAIN, "subject")
    with pytest.raises(ValueError):
        monotonicity("every", DOMAIN, "scope", max_checks=215)
    assert monotonicity("every", DOMAIN, "scope", max_checks=216).checked == 216


def test_demo(capsys):
    main()
    output = capsys.readouterr().out
    assert "2 of 3): True" in output
    assert "2 of 4): False" in output
