"""Inspect scope, proof rules and countermodels for parser-generated formulas."""

from examples.scope_demo import input_pairs, load_rows, reading_model
from semantics.composition import analyze
from semantics.equivalence import group_readings
from semantics.inference import World, check_entailment, enumerate_models
from semantics.interpreter import satisfies
from semantics.logic import Atom, Exists, Var


def reading_worlds():
    return tuple(
        World(row["world_id"], reading_model(input_pairs(row))) for row in load_rows()
    )


def _facts(world):
    model = world.model
    for name, extension in sorted(model.unary.items()):
        print(f"    {name} = {sorted(extension)}")
    for name, extension in sorted(model.binary.items()):
        print(f"    {name} = {sorted(extension)}")


def report(title, premises, conclusion, worlds):
    result = check_entailment(premises, conclusion, worlds)
    print(f"  {title} | {result.status}")
    print(
        f"    Checked {result.checked}, premises true in {result.premise_models}, "
        f"countermodels {result.counterexamples}"
    )
    if result.vacuous_within_bound:
        print("    No world in this search satisfies all premises.")
    witness = result.first_countermodel
    if witness:
        truths = [satisfies(witness.model, p) for p in premises]
        conclusion_truth = satisfies(witness.model, conclusion)
        if not all(truths) or conclusion_truth:
            raise RuntimeError("Countermodel failed independent re-evaluation.")
        print(f"    {witness.identifier} | premises {truths}, conclusion {conclusion_truth}")
        _facts(witness)


def main():
    worlds = reading_worlds()
    for sentence in (
        "Every student reads a book.",
        "A student reads a book.",
        "Every student reads every book.",
    ):
        (analysis,) = analyze(sentence)
        groups = group_readings(analysis.readings)
        print(f"\n{sentence} | {len(analysis.readings)} scope orders, {len(groups)} group(s)")
        if len(groups) == 1:
            for reading, reason in groups[0].alternatives:
                print(f"  Retained {reading.scope} derivation, grouped by {reason}.")
        else:
            each, shared = (r.formula for r in analysis.readings)
            report("each => shared", [each], shared, worlds)
            report("shared => each", [shared], each, worlds)

    print("\nDoes 'Every student sleeps' entail 'Some student sleeps'?")
    models = tuple(enumerate_models({"Alice", "Bob"}, unary={"Student", "Sleeps"}))
    every = analyze("Every student sleeps.")[0].readings[0].formula
    some = analyze("Some student sleeps.")[0].readings[0].formula
    x = Var("x")
    existence = Exists(x, Atom("Student", x))
    report("without existence", [every], some, models)
    report("with a student", [every, existence], some, models)


if __name__ == "__main__":
    main()
