import csv
from dataclasses import replace
from pathlib import Path

from examples.evaluate_scope import evaluate, write_results
from examples.scope_demo import REFERENCE, readings
from semantics.composition import analyze
from semantics.logic import Atom, Const, Not
from semantics.parser import ParseError


def test_metrics_and_controls():
    report, cases = evaluate()
    assert report["exact_sentences"] == 3
    assert report["required_cases"] == {"correct": 64, "total": 64}
    assert report["failures"] == []
    assert report["diagnostic_ids"] == ["W07", "W10"]
    assert [s["actual_groups"] for s in report["sentence_results"]] == [2, 1, 1]
    assert {k: v["bits"].count("1") for k, v in report["readings"].items()} == {
        "each": 9,
        "shared": 7,
        "all_pairs": 1,
        "any_pair": 15,
    }
    scores = report["shared_comparison"]
    assert scores["parser"] == {
        "overall": {"correct": 16, "total": 16},
        "contrasts": {"correct": 2, "total": 2},
    }
    assert scores["surface_only"] == {
        "overall": {"correct": 14, "total": 16},
        "contrasts": {"correct": 0, "total": 2},
    }
    assert [r["world_id"] for r in cases if r["pred_each"] != r["gold_shared"]] == [
        "W07",
        "W10",
    ]


def test_checked_in_results_reproducible(tmp_path):
    write_results(tmp_path, *evaluate())
    directory = Path(__file__).resolve().parents[1] / "results"
    for name in ("scope_metrics.json", "scope_predictions.csv", "scope_explorer.html"):
        assert (tmp_path / name).read_text(encoding="utf-8") == (directory / name).read_text(
            encoding="utf-8"
        )


def test_labels_cannot_change_predictions(tmp_path):
    with REFERENCE.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    rows[0]["gold_all_pairs"] = "1"
    changed = tmp_path / "changed.csv"
    with changed.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    original, _ = evaluate()
    report, _ = evaluate(changed)
    assert report["dataset_sha256"] != original["dataset_sha256"]
    for key, details in original["readings"].items():
        assert report["readings"][key]["bits"] == details["bits"]
    assert report["required_cases"]["correct"] == 63
    (failure,) = report["failures"]
    assert failure["world_id"] == "W01"
    assert failure["expected"] is True and failure["actual"] is False


def change_first(transform):
    def parser(sentence):
        (tree,) = analyze(sentence)
        if sentence == "Every student reads a book.":
            return (replace(tree, readings=transform(*tree.readings)),)
        return (tree,)

    return parser


def test_missing_reading_keeps_denominator():
    report, cases = evaluate(parser=change_first(lambda a, b: (a,)))
    assert report["exact_sentences"] == 2
    assert report["required_cases"] == {"correct": 48, "total": 64}
    assert len(report["failures"]) == 16
    assert all(f["stage"] == "generation" for f in report["failures"])
    assert all(r["pred_shared"] is None for r in cases)
    assert report["shared_comparison"]["parser"]["overall"] == {"correct": 0, "total": 16}


def test_spurious_reading_fails_exact_set():
    def extra(a, b):
        return a, b, replace(b, scope="unexpected", formula=Not(readings()["shared"]))

    report, _ = evaluate(parser=change_first(extra))
    assert report["exact_sentences"] == 2
    assert len(report["sentence_results"][0]["extra_forms"]) == 1


def test_wrong_formula_cannot_pass_by_agreeing_in_this_sample():
    # Double negation falls outside this project's explicit rule set.
    def changed(a, b):
        return a, replace(b, formula=Not(Not(b.formula)))

    report, _ = evaluate(parser=change_first(changed))
    assert report["readings"]["shared"]["truth_correct"] == 16
    assert report["exact_sentences"] == 2
    assert report["required_cases"]["correct"] == 48


def test_undefined_query_is_recorded():
    def undefined(a, b):
        return a, replace(b, formula=Atom("Dances", Const("Alice")))

    report, _ = evaluate(parser=change_first(undefined))
    assert len(report["failures"]) == 16
    assert "UnknownPredicateError" in report["failures"][0]["error"]


def test_generation_failures_are_visible():
    def broken(sentence):
        raise ParseError("No parse")

    report, _ = evaluate(parser=broken)
    assert report["required_cases"] == {"correct": 0, "total": 64}
    assert report["exact_sentences"] == 0
    assert len(report["failures"]) == 64
    assert all("No parse" in failure["error"] for failure in report["failures"])


def test_offline_report_embeds_predictions(tmp_path):
    import json

    report, cases = evaluate()
    write_results(tmp_path, report, cases)
    page = (tmp_path / "scope_explorer.html").read_text(encoding="utf-8")
    data = page.split('<script id="predictions" type="application/json">')[1].split(
        "</script>"
    )[0]
    assert json.loads(data) == cases
    assert "__SCOPE_ROWS__" not in page


def test_failed_run_still_exports_metrics(tmp_path):
    report, cases = evaluate(parser=change_first(lambda a, b: (a,)))
    write_results(tmp_path, report, cases)
    assert (tmp_path / "scope_metrics.json").is_file()
    assert (tmp_path / "scope_predictions.csv").is_file()
    assert not (tmp_path / "scope_explorer.html").exists()
