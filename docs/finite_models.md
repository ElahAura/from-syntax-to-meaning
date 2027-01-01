# Finite models and atomic formulas

A model has a nonempty domain D and an interpretation I. In this fragment,
each entity is a string that names itself. Predicate names are case sensitive
and have one fixed arity. A unary predicate denotes a subset of D. A binary
predicate denotes a subset of D × D.

For a well-formed query, the truth conditions are

- M ⊨ P(a) if and only if a ∈ I(P).
- M ⊨ R(a,b) if and only if (a,b) ∈ I(R).

## Reference world

The domain is {Alice, Bob, Emma}. Students are Alice and Bob. The only
teacher is Emma. Alice admires Emma. Nobody sleeps.

| Query | Expected result | Reason |
| --- | --- | --- |
| Student(Alice) | True | Alice is a student. |
| Teacher(Bob) | False | Emma is the only teacher. |
| Admires(Alice, Emma) | True | The relation contains (Alice, Emma). |
| Admires(Emma, Alice) | False | The relation lacks the reverse pair. |
| Sleeps(Bob) | False | Sleeps has an empty extension. |
| Dances(Alice) | UnknownPredicateError | Dances has no interpretation. |

Adding Dances with an empty set makes Dances(Alice) false. The test suite
checks both cases. It also checks that a self-pair such as (Bob, Bob) is legal.

## Reproduce the checks

Run these commands from the repository root with the virtual environment active.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m examples.atomic_demo
```

## Implementation and limits

- `semantics/model.py` validates the domain, predicate arities and relation
  members at construction. It stores read-only copies of the input sets.
- `Model.evaluate("Admires", "Alice", "Emma")` checks the predicate, argument
  count and entity names in that order, then tests membership.
- `tests/test_model.py` checks truth conditions and error handling independently
  of the demonstration output.
- The API accepts a predicate name and individual arguments. Parsing text,
  variables, connectives, quantifiers and scope are outside this milestone.
