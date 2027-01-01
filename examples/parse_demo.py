"""Inspect a sentence, constituent types, closed logical forms and truth values."""

import argparse

from examples.scope_demo import input_pairs, load_rows, reading_model
from semantics.composition import analyze
from semantics.interpreter import satisfies
from semantics.logic import format_formula
from semantics.model import Model, UnknownEntityError, UnknownPredicateError
from semantics.parser import ParseError


def classroom() -> Model:
    """A six-entity example. The reading relation follows W07."""
    return Model(
        {"Alice", "Bob", "Emma", "David", "Atlas", "Dune"},
        {
            "Student": {"Alice", "Bob"},
            "Teacher": {"Emma", "David"},
            "Book": {"Atlas", "Dune"},
            "Sleeps": {"Bob"},
            "Smiles": {"Alice", "David"},
        },
        {
            "Admires": {("Alice", "Emma"), ("Bob", "David")},
            "Reads": {("Alice", "Atlas"), ("Bob", "Dune")},
            "Sees": {("Alice", "Bob"), ("Emma", "David")},
            "Near": {("Alice", "Bob"), ("Bob", "Alice")},
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sentence", nargs="?", default="Every student reads a book.")
    parser.add_argument(
        "--trace", action="store_true", help="Show every typed composition step."
    )
    parser.add_argument(
        "--world",
        choices=[f"W{i:02d}" for i in range(1, 17)],
        help="Use one four-entity book world instead of the classroom.",
    )
    options = parser.parse_args()

    try:
        analyses = analyze(options.sentence)
    except ParseError as exc:
        parser.error(f"{type(exc).__name__}: {exc}")

    if options.world:
        row = next(row for row in load_rows() if row["world_id"] == options.world)
        world = reading_model(input_pairs(row))
    else:
        world = classroom()

    print(f"Sentence: {options.sentence}")
    print(f"Model: {options.world or 'classroom'}")
    print(f"Trees: {len(analyses)} | Readings: {sum(len(a.readings) for a in analyses)}")
    for index, analysis in enumerate(analyses, 1):
        print(f"\nTree {index}: {analysis.tree.brackets()}")
        shared = 0
        if options.trace and len(analysis.readings) > 1:
            print("  Shared derivation")
            for steps in zip(*(r.steps for r in analysis.readings)):
                if not all(step == steps[0] for step in steps):
                    break
                print(f"    {steps[0]}")
                shared += 1
        for reading in analysis.readings:
            print(f"  {reading.scope}: {format_formula(reading.formula)}")
            if options.trace:
                for step in reading.steps[shared:]:
                    print(f"    {step}")
            try:
                truth = satisfies(world, reading.formula)
            except (UnknownPredicateError, UnknownEntityError) as exc:
                parser.error(f"{type(exc).__name__}: {exc}. Try the default classroom.")
            print(f"  Truth: {truth}")


if __name__ == "__main__":
    main()
