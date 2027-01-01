"""Evaluate the two generated scope readings against a fixed, labelled table."""

from examples.scope_demo import input_pairs, load_rows, reading_model, readings
from semantics.composition import analyze
from semantics.interpreter import satisfies
from semantics.logic import format_formula

SENTENCE = "Every student reads a book."
EXPECTED = {"surface": "each", "inverse": "shared"}


def main() -> None:
    analyses = analyze(SENTENCE)
    if len(analyses) != 1:
        raise SystemExit(f"Expected one tree, got {len(analyses)}.")
    generated = analyses[0].readings
    forms = {reading.scope: reading.formula for reading in generated}
    if len(generated) != 2 or forms.keys() != EXPECTED.keys():
        raise SystemExit("Expected one surface reading and one inverse reading.")

    # Phase 2 formulas are references only. Predictions come from analyze().
    reference = readings()
    for label, key in EXPECTED.items():
        if forms[label] != reference[key]:
            raise SystemExit(
                f"{label} formula mismatch. Expected {format_formula(reference[key])}, "
                f"got {format_formula(forms[label])}"
            )

    rows = load_rows()
    results = []
    for row in rows:
        model = reading_model(input_pairs(row))
        results.append({k: satisfies(model, formula) for k, formula in forms.items()})

    contrasts, failures = [], []
    print(f"{SENTENCE} | 1 tree | 2 matching logical forms")
    for label, key in EXPECTED.items():
        correct = 0
        for row, result in zip(rows, results, strict=True):
            gold = row[f"gold_{key}"] == "1"
            if result[label] == gold:
                correct += 1
            else:
                failures.append(
                    f"{row['world_id']} {label}: expected {gold}, got {result[label]}"
                )
        print(f"{label}: {correct}/{len(rows)} correct")

    for row, result in zip(rows, results, strict=True):
        different = result["surface"] != result["inverse"]
        if different:
            contrasts.append(row["world_id"])
        if different != (row["distinguishes_scope"] == "1"):
            failures.append(f"{row['world_id']} scope contrast mismatch")
    print("Contrasting worlds:", ", ".join(contrasts))
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
