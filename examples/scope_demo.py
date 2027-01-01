"""Check four hand-built formulas against the 16 pre-labelled reading worlds."""

import csv
from collections import Counter
from pathlib import Path

from semantics.model import Model

from semantics.interpreter import satisfies
from semantics.logic import And, Atom, Exists, ForAll, Implies, Var, format_formula

REFERENCE = Path(__file__).resolve().parents[1] / "data" / "scope_gold_16.csv"
PAIRS = {
    "alice_atlas": ("Alice", "Atlas"),
    "alice_dune": ("Alice", "Dune"),
    "bob_atlas": ("Bob", "Atlas"),
    "bob_dune": ("Bob", "Dune"),
}


def readings():
    """Two scope readings and two controls, constructed without the CSV."""
    x, y = Var("x"), Var("y")
    student = Atom("Student", x)
    book = Atom("Book", y)
    reads = Atom("Reads", x, y)
    return {
        "each": ForAll(x, Implies(student, Exists(y, And(book, reads)))),
        "shared": Exists(y, And(book, ForAll(x, Implies(student, reads)))),
        "all_pairs": ForAll(x, Implies(student, ForAll(y, Implies(book, reads)))),
        "any_pair": Exists(x, And(student, Exists(y, And(book, reads)))),
    }


def reading_model(pairs: set[tuple[str, str]]) -> Model:
    """Only the four possible reading facts may vary across the 16 worlds."""
    if not pairs <= set(PAIRS.values()):
        raise ValueError("Unexpected student-book pair.")
    students, books = {"Alice", "Bob"}, {"Atlas", "Dune"}
    return Model(
        domain=students | books,
        unary={"Student": students, "Book": books},
        binary={"Reads": pairs},
    )


def load_rows(path: Path = REFERENCE) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if [row["world_id"] for row in rows] != [f"W{i:02d}" for i in range(1, 17)]:
        raise ValueError("Expected W01 through W16 in order.")
    if any(v not in {"0", "1"} for row in rows for k, v in row.items() if k != "world_id"):
        raise ValueError("The reference table must use binary values.")
    if len({tuple(row[k] for k in PAIRS) for row in rows}) != 16:
        raise ValueError("Each input pattern must occur exactly once.")
    return rows


def input_pairs(row: dict[str, str]) -> set[tuple[str, str]]:
    return {pair for column, pair in PAIRS.items() if row[column] == "1"}


def main() -> None:
    rows = load_rows()
    formulas = readings()
    print("Every student reads a book")
    for name, formula in formulas.items():
        print(f"  {name:10} {format_formula(formula)}")

    # Compute predictions from input facts before consulting any expected label.
    results = []
    for row in rows:
        model = reading_model(input_pairs(row))
        results.append({k: satisfies(model, f) for k, f in formulas.items()})

    correct, combinations = Counter(), Counter()
    contrasts, errors = [], []
    for row, predictions in zip(rows, results, strict=True):
        world = row["world_id"]
        for key, actual in predictions.items():
            expected = row[f"gold_{key}"] == "1"
            if actual == expected:
                correct[key] += 1
            else:
                errors.append(f"{world} {key}: expected {expected}, got {actual}")
        each, shared = predictions["each"], predictions["shared"]
        combinations[each, shared] += 1
        if each != shared:
            contrasts.append(world)
        if (each != shared) != (row["distinguishes_scope"] == "1"):
            errors.append(f"{world}: scope contrast mismatch")

    for key in formulas:
        print(f"{key}: {correct[key]}/{len(rows)} correct")
    for label, values in [
        ("Both", (True, True)),
        ("Each only", (True, False)),
        ("Shared only", (False, True)),
        ("Neither", (False, False)),
    ]:
        print(f"{label}: {combinations[values]}")
    print("Different readings:", ", ".join(contrasts))
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    main()
