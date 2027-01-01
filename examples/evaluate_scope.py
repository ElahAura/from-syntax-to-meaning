"""Score generated meanings and truth values separately on the fixed book worlds."""

import argparse
import csv
import json
from hashlib import sha256
from pathlib import Path

from examples.scope_demo import (
    PAIRS,
    REFERENCE,
    input_pairs,
    load_rows,
    reading_model,
    readings,
)
from semantics.calculus import SemanticTypeError
from semantics.composition import analyze
from semantics.equivalence import equivalence_rule, group_readings
from semantics.inference import World
from semantics.logic import format_formula
from semantics.vectors import MeaningSpace

TASKS = {
    "Every student reads a book.": {"surface": "each", "inverse": "shared"},
    "Every student reads every book.": {"surface": "all_pairs"},
    "A student reads a book.": {"surface": "any_pair"},
}
KEYS = ("each", "shared", "all_pairs", "any_pair")


def _predict(space, parser):
    """Generate every prediction before looking at the reference formulas or labels."""
    predictions = {}
    for sentence in TASKS:
        try:
            analyses = parser(sentence)
            candidates = [r for tree in analyses for r in tree.readings]
            groups = group_readings(candidates)
        except (SemanticTypeError, ValueError, LookupError) as exc:
            predictions[sentence] = ([], f"{type(exc).__name__}: {exc}")
            continue
        entries = []
        for group in groups:
            formula = group.representative.formula
            try:
                vector, error = space.vector(formula), None
            except (ValueError, LookupError) as exc:
                vector, error = None, f"{type(exc).__name__}: {exc}"
            entries.append((group, vector, error))
        predictions[sentence] = (entries, None)
    return predictions


def _cases(expected, entries, error):
    """Match by retrieval role, never by choosing the most accurate vector."""
    slots = {}
    consumed = set()
    for role, label in expected.items():
        matches = [
            i
            for i, (group, _, _) in enumerate(entries)
            if i not in consumed and any(member.scope == role for member in group.members)
        ]
        if len(matches) == 1:
            index = matches[0]
            consumed.add(index)
            slots[label] = entries[index]
        else:
            slots[label] = (
                None,
                None,
                error or f"Expected one {role} group, found {len(matches)}",
            )
    extras = [
        format_formula(group.representative.formula)
        for i, (group, _, _) in enumerate(entries)
        if i not in consumed
    ]
    return slots, extras


def evaluate(path=REFERENCE, *, parser=analyze):
    """Return a metrics dictionary and a table with one record per world."""
    rows = load_rows(path)
    space = MeaningSpace(World(r["world_id"], reading_model(input_pairs(r))) for r in rows)
    generated = _predict(space, parser)
    reference = readings()
    report = {
        "dataset": Path(path).name,
        "dataset_sha256": sha256(
            Path(path).read_text(encoding="utf-8").encode("utf-8")
        ).hexdigest(),
        "worlds": len(rows),
        "weighting": "uniform",
        "sentence_results": [],
        "readings": {},
        "failures": [],
    }
    cases = []
    for row in rows:
        cases.append(
            {"world_id": row["world_id"], **{name: int(row[name]) for name in PAIRS}}
        )
    passed = 0
    for sentence, roles in TASKS.items():
        entries, parse_error = generated[sentence]
        slots, extras = _cases(roles, entries, parse_error)
        sent = {
            "sentence": sentence,
            "expected_groups": len(roles),
            "actual_groups": len(entries),
            "extra_forms": extras,
            "missing": [],
            "mismatched": [],
            "error": parse_error,
        }
        for key, (group, vector, error) in slots.items():
            expected = reference[key]
            actual = None if group is None else group.representative.formula
            form_ok = actual is not None and equivalence_rule(actual, expected) is not None
            if actual is None:
                sent["missing"].append(key)
            elif not form_ok:
                sent["mismatched"].append(key)
            gold = tuple(r["gold_" + key] == "1" for r in rows)
            score = 0
            for index, (case, truth) in enumerate(zip(cases, gold, strict=True)):
                prediction = None if vector is None else vector.values[index]
                case["gold_" + key] = int(truth)
                case["pred_" + key] = None if prediction is None else int(prediction)
                truth_ok = prediction is truth
                score += int(truth_ok)
                if form_ok and truth_ok:
                    passed += 1
                else:
                    stage = "generation" if not form_ok else "evaluation"
                    report["failures"].append(
                        {
                            "sentence": sentence,
                            "world_id": case["world_id"],
                            "reading": key,
                            "stage": stage,
                            "expected_formula": format_formula(expected),
                            "actual_formula": None
                            if actual is None
                            else format_formula(actual),
                            "expected": truth,
                            "actual": prediction,
                            "error": error,
                        }
                    )
            report["readings"][key] = {
                "formula": None if actual is None else format_formula(actual),
                "matches_reference": form_ok,
                "truth_correct": score,
                "total": len(rows),
                "bits": None if vector is None else vector.bits,
            }
        sent["exact"] = not (extras or sent["missing"] or sent["mismatched"] or parse_error)
        report["sentence_results"].append(sent)

    diagnostic = []
    for case, row in zip(cases, rows, strict=True):
        contrast = case["gold_each"] != case["gold_shared"]
        if contrast != (row["distinguishes_scope"] == "1"):
            raise ValueError(f"Inconsistent contrast label for {case['world_id']}.")
        case["contrast"] = int(contrast)
        if contrast:
            diagnostic.append(case)

    # The single-reading baseline reuses the generated surface prediction for shared.
    def score(records, prediction):
        return {
            "correct": sum(r[prediction] == r["gold_shared"] for r in records),
            "total": len(records),
        }

    report["diagnostic_ids"] = [r["world_id"] for r in diagnostic]
    report["shared_comparison"] = {
        name: {"overall": score(cases, key), "contrasts": score(diagnostic, key)}
        for name, key in (("parser", "pred_shared"), ("surface_only", "pred_each"))
    }
    report["exact_sentences"] = sum(s["exact"] for s in report["sentence_results"])
    report["required_cases"] = {"correct": passed, "total": len(rows) * len(KEYS)}
    return report, cases


def write_results(directory, report, cases):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "scope_metrics.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with (directory / "scope_predictions.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=cases[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(cases)
    if not report["failures"] and report["exact_sentences"] == len(TASKS):
        template = (
            Path(__file__).with_name("scope_explorer.html.in").read_text(encoding="utf-8")
        )
        payload = json.dumps(cases, separators=(",", ":")).replace("<", r"\u003c")
        page = template.replace("__SCOPE_ROWS__", payload)
        (directory / "scope_explorer.html").write_text(page, encoding="utf-8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--output-dir", type=Path, help="Write metrics and predictions to this folder."
    )
    options = cli.parse_args()
    report, cases = evaluate()
    if options.output_dir:
        write_results(options.output_dir, report, cases)
    print(f"Exact sets of readings: {report['exact_sentences']}/{len(TASKS)} sentences")
    result = report["required_cases"]
    print(f"Required formula and truth checks: {result['correct']}/{result['total']}")
    for name, scores in report["shared_comparison"].items():
        overall, contrasts = scores["overall"], scores["contrasts"]
        print(
            f"Shared reading | {name}: {overall['correct']}/{overall['total']} overall, "
            f"{contrasts['correct']}/{contrasts['total']} on contrasts"
        )
    print("Contrasts:", ", ".join(report["diagnostic_ids"]))
    if report["failures"] or report["exact_sentences"] != len(TASKS):
        raise SystemExit("Mismatch detected. Run with --output-dir for diagnostic details.")


if __name__ == "__main__":
    main()
