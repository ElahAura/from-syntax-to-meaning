# From an atomic query to a quantified formula

The sentence “Every student reads a book” allows a different book for each
student. It can also describe one book that all students read. The interpreter
can check either reading once it receives a logical formula. The example
constructs the two formulas by hand. An English parser will be a separate step.

## Run the checks

From the repository root with the virtual environment active, run

```bash
python -m pytest -q
python -m examples.scope_demo
```

The first command includes the Phase 1 tests. The second prints the formulas,
agreement with the fixed labels, and which worlds distinguish the readings.
It returns a nonzero exit status on a disagreement.

## How a formula gets a truth value

1. In `semantics/logic.py`, a `Var` gets its value from an assignment. A
   `Const` names an entity directly. An `Atom` applies a predicate to terms.
2. `satisfies` in `semantics/interpreter.py` checks the entire formula before
   evaluating it. This catches an unknown predicate even in a branch that a
   short-circuiting Boolean operation could skip.
3. `ForAll` tries every entity, while `Exists` needs one witness. Each candidate
   receives a local assignment. This keeps the outer value of a variable intact
   if a nested quantifier binds the same name.
4. Once the arguments have values, the interpreter calls the Phase 1
   `Model.evaluate` method. Ordered pair membership still determines who reads what.

For example, run this in Python from the repository root.

```python
from semantics.interpreter import satisfies
from semantics.logic import Atom, ForAll, Implies, Var, free_variables
from semantics.model import Model

world = Model(
    domain={"Alice", "Bob"},
    unary={"Student": {"Alice", "Bob"}, "Sleeps": {"Alice"}},
    binary={},
)
x = Var("x")
asleep = Atom("Sleeps", x)
everyone_asleep = ForAll(x, Implies(Atom("Student", x), asleep))

assert free_variables(asleep) == {"x"}
assert satisfies(world, asleep, {"x": "Alice"})
assert not satisfies(world, asleep, {"x": "Bob"})
assert not free_variables(everyone_asleep)
assert not satisfies(world, everyone_asleep)
```

Removing both people from the student set leaves a nonempty domain. Now no
student can falsify the universal. The corresponding existential with a
conjunction remains false because there is no student to serve as a witness.

## The scope experiment

The input facts in `data/scope_gold_16.csv` describe the four possible
student–book pairs for Alice, Bob, Atlas and Dune. The 16 rows cover all
subsets of those four pairs. This pre-labelled Unit 13 table predates the
interpreter. Only those four fact columns build the reading relation. The
expected-answer columns are used solely to check predictions.

| Reading | Formula | Worlds where true |
| --- | --- | --- |
| Each student reads at least one book | ∀x.(Student(x) → ∃y.(Book(y) ∧ Reads(x,y))) | 9 |
| One book is read by every student | ∃y.(Book(y) ∧ ∀x.(Student(x) → Reads(x,y))) | 7 |
| Every student reads every book | ∀x.(Student(x) → ∀y.(Book(y) → Reads(x,y))) | 1 |
| A student reads a book | ∃x.(Student(x) ∧ ∃y.(Book(y) ∧ Reads(x,y))) | 15 |

In W07, Alice reads only Atlas and Bob reads only Dune. Each has a book.
Neither book is shared. W08 adds one fact, Bob reads Atlas. The first
reading stays true and the shared-book reading becomes true. W10 reverses
the W07 pairings and separates the two readings again.

A single shared book can serve as the witness for each student. W07
disproves the converse. The checks measure formula evaluation on this
fixed set of worlds. They do not measure English parsing or human preferences.

## Where to inspect failures

- `tests/test_interpreter.py` covers assignment, shadowing, free variables,
  equality, connectives, empty restrictions and errors.
- `tests/test_scope.py` checks each formula in each world, both contrast
  worlds, a one-pair change and consistent renaming of bound variables.
- `examples/scope_demo.py` contains the hand-built formulas and the scoring code.

Python 3.12 or newer is required for the type aliases. The reference run used
Python 3.14.2 and pytest 9.2.0. Runtime evaluation uses the standard library.
