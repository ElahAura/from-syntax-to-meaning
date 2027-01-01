"""Inspect finite monotonicity results and strict-majority counterexamples."""

from semantics.quantifiers import monotonicity, quantify


def main():
    domain = {"Alice", "Bob", "Emma"}
    print(f"Domain: {sorted(domain)}")
    print(f"{'Determiner':12}{'Restrictor':14}{'Scope':14}Checks per position")
    for word in ("every", "some", "no", "most"):
        left = monotonicity(word, domain, "restrictor")
        right = monotonicity(word, domain, "scope")
        print(f"{word:12}{left.direction:14}{right.direction:14}{left.checked}")

    print("\nWhy 'most' has neither direction in its restrictor")
    profile = monotonicity("most", domain, "restrictor")
    for name, failure in [
        ("Upward", profile.upward_failure),
        ("Downward", profile.downward_failure),
    ]:
        if failure:
            print(f"{name} fails with scope {sorted(failure.fixed)}")
            print(
                f"  {sorted(failure.smaller)} -> {sorted(failure.larger)}: "
                f"{failure.before} -> {failure.after}"
            )
    students = {"Alice", "Bob", "Emma"}
    smiling = {"Alice", "Bob", "David"}
    print(f"\nMost students smile (2 of 3): {quantify('most', students, smiling)}")
    print(
        f"After adding a non-smiling student (2 of 4): "
        f"{quantify('most', students | {'Eva'}, smiling)}"
    )


if __name__ == "__main__":
    main()
