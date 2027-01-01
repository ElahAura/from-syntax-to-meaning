"""Compute exact meaning vectors for the book and teacher examples."""

import argparse
from itertools import product

from examples.inference_demo import reading_worlds
from semantics.composition import analyze
from semantics.inference import World
from semantics.model import Model
from semantics.vectors import MeaningSpace


def teacher_worlds():
    """Alice changes slowest. Each student admires nobody, Emma, David or both."""
    choices = ((), ("Emma",), ("David",), ("Emma", "David"))
    for i, (alice, bob) in enumerate(product(choices, repeat=2), start=1):
        pairs = {("Alice", t) for t in alice} | {("Bob", t) for t in bob}
        model = Model(
            {"Alice", "Bob", "Emma", "David"},
            {"Student": {"Alice", "Bob"}, "Teacher": {"Emma", "David"}},
            {"Admires": pairs},
        )
        yield World(f"T{i:02d}", model)


def vectors(scenario="books"):
    if scenario == "books":
        space = MeaningSpace(reading_worlds())
        verb, noun = "reads", "book"
    elif scenario == "teachers":
        space = MeaningSpace(teacher_worlds())
        verb, noun = "admires", "teacher"
    else:
        raise ValueError("Unknown scenario.")
    (mixed,) = analyze(f"Every student {verb} a {noun}.")
    (control,) = analyze(f"Every student {verb} every {noun}.")
    orders = {r.scope: space.vector(r.formula) for r in mixed.readings}
    both_orders = [space.vector(r.formula) for r in control.readings]
    if len(both_orders) != 2 or both_orders[0] != both_orders[1]:
        raise ValueError("The two universal orders must agree.")
    return orders["surface"], orders["inverse"], both_orders[0]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--scenario", choices=("books", "teachers"), default="books")
    scenario = cli.parse_args().scenario
    each, shared, all_pairs = vectors(scenario)
    ids = each.space.ids
    print(f"{scenario.title()} | {ids[0]} to {ids[-1]} | 16 equally weighted worlds")
    for label, event in [
        ("Each", each),
        ("Shared", shared),
        ("All pairs", all_pairs),
        ("Each only", each & ~shared),
    ]:
        bits = " ".join(event.bits[i : i + 4] for i in range(0, len(ids), 4))
        print(f"{label:10} {bits}   P = {event.probability()}")
    print("Different truth values:", ", ".join((~each.iff(shared)).true_ids))
    print(f"P(shared | each) = {shared.probability(each)}")
    print(f"P(each | shared) = {each.probability(shared)}")
    print(f"P(all pairs | shared) = {all_pairs.probability(shared)}")
    print(f"P(shared | all pairs) = {shared.probability(all_pairs)}")
    print(f"Shared surprisal: {shared.surprisal():.4f} bits")
    print(f"Shared surprisal given each: {shared.surprisal(each):.4f} bits")
    print(f"Reduction: {shared.surprisal() - shared.surprisal(each):.4f} bits")


if __name__ == "__main__":
    main()
