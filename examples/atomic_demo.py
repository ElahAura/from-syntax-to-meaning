"""Run from the repository root with python -m examples.atomic_demo."""

from semantics.model import Model, UnknownPredicateError


def main() -> None:
    world = Model(
        domain={"Alice", "Bob", "Emma"},
        unary={"Student": {"Alice", "Bob"}, "Teacher": {"Emma"}, "Sleeps": set()},
        binary={"Admires": {("Alice", "Emma")}},
    )

    queries = [
        ("Student", "Alice"),
        ("Teacher", "Bob"),
        ("Admires", "Alice", "Emma"),
        ("Admires", "Emma", "Alice"),
        ("Sleeps", "Bob"),
        ("Dances", "Alice"),
    ]
    for predicate, *arguments in queries:
        expression = f"{predicate}({', '.join(arguments)})"
        try:
            result = world.evaluate(predicate, *arguments)
        except UnknownPredicateError as error:
            print(f"{expression} -> {type(error).__name__}")
        else:
            print(f"{expression} -> {result}")


if __name__ == "__main__":
    main()
