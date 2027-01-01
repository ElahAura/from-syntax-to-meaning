# Quantifier scope and inference

Run from the repository root with the virtual environment active.

```bash
python -m examples.inference_demo
python -m examples.quantifier_demo
python -m pytest -q -W error
```

## Reading the evidence

A countermodel makes every premise true and the conclusion false. A single
countermodel refutes an entailment. The inference module returns the number
of worlds checked, the number satisfying all premises, the number of
countermodels and the first countermodel with its full interpretation.

- `COUNTERMODEL_FOUND` supplies a witness that can be checked again.
- `NO_COUNTERMODEL_WITHIN_BOUND` records agreement with the implication
  throughout the supplied worlds. A more general claim needs a proof.
- `vacuous_within_bound` flags that no supplied world satisfied all premises.
  A larger search might still contain a model of the premises.

For example, this checks the first failure returned by the program.

```python
from examples.inference_demo import reading_worlds
from semantics.composition import analyze
from semantics.inference import check_entailment
from semantics.interpreter import satisfies

tree, = analyze("Every student reads a book.")
each, shared = (r.formula for r in tree.readings)
result = check_entailment([each], shared, reading_worlds())
witness = result.first_countermodel
assert witness is not None and witness.identifier == "W07"
assert satisfies(witness.model, each)
assert not satisfies(witness.model, shared)
print(sorted(witness.model.binary["Reads"]))
```

The 16 reading worlds fix the students, books and four possible ordered
student–book pairs. Only the reading facts vary. The inference calculation
uses the input facts and parser-generated formulas. The reference labels
are not inputs to the inference algorithm.

## P1. How enlarging a set changes a quantified claim

Let A be the restrictor, B the scope, and A ⊆ A′. An upward inference in the
first argument goes from Q(A,B) to Q(A′,B). A downward inference goes in the
opposite direction. The second argument is tested analogously.

| Determiner | Finite truth condition | Restrictor | Scope |
| --- | --- | --- | --- |
| every | A ⊆ B | downward | upward |
| a, some | A ∩ B ≠ ∅ | upward | upward |
| no | A ∩ B = ∅ | downward | downward |
| most | 2 × cardinality(A ∩ B) > cardinality(A) | neither | upward |

If some A is B, a witness in A ∩ B remains in A′ ∩ B. The same reasoning
works when enlarging B. For every, use the inclusion chain A ⊆ A′ ⊆ B ⊆ B′.
For no, shrinking either set preserves disjointness.

For most, expanding B preserves the denominator and cannot decrease the
numerator. To refute both directions for A, fix B = {Alice, Bob}. Enlarging
{Alice} to {Alice, Emma} changes a strict majority to a tie. Enlarging
{Alice, Emma} to {Alice, Bob, Emma} turns a tie into a strict majority.
The counting module treats ties and an empty restrictor as false. All four
determiners are conservative because replacing B by A ∩ B preserves the
intersection with A.

The counting extension for most is available in the set API. The English
parser still accepts the Phase 3 determiners every, a, some and no.

## P2. A shared witness implies individual coverage

Let S be the students, B the books and R the reading relation.

- E says ∀x.(S(x) → ∃y.(B(y) ∧ R(x,y))).
- H says ∃y.(B(y) ∧ ∀x.(S(x) → R(x,y))).

Assume H and choose a witnessing book b. For any student s, R(s,b) holds.
Use b as the existential witness for s in E. Thus H entails E. If there
are no students, E holds vacuously and the implication still holds.

The converse fails in W07. Alice reads only Atlas and Bob reads only Dune.
Both have a book, but neither book is read by both. W10 reverses the two
pairings. There are exactly two countermodels in the fixed 16-world table.

The direction changes for “Some student admires every teacher.” A single
student who admires all teachers witnesses a student for each teacher. If
only Alice admires Emma and only Bob admires David, each teacher has an
admirer but no student admires both teachers.

## P3. Independent existential quantifiers can exchange scope

The two orders in “A student reads a book” hold exactly when there exists
a pair (s,b) in S × B with R(s,b). Given witnesses for either order, choose
the same book and student in the other order. Their roles in R are unchanged.
If either restriction is empty, both readings are false.

The code licenses this exchange only for two successive existential
restrictions joined by conjunction, with distinct binders and independent
restrictions. In particular, an inner restriction mentioning the outer
variable cannot move across that binder.

## P4. Independent universal quantifiers can exchange scope

“Every student reads every book” requires S × B ⊆ R in both orders. A missing
pair falsifies both. If either restriction is empty, both readings are true.
The implementation uses the corresponding pattern of two restricted
universals with implication. It leaves mixed quantifier orders separate.

These rules preserve the inner formula and its argument order. Alpha
equivalence is checked separately by comparing the distance to the nearest
binder and preserving the identities of free variables and constants. Each
group retains all derivations and its reason for merging. If no rule
matches, the equivalence question stays open unless a distinguishing
model is found. These rules form an intentionally incomplete procedure.

## P5. An existential conclusion needs a witness

Suppose all students sleep and at least one student exists. Choose that
student. The universal premise entails that the chosen student sleeps,
witnessing “Some student sleeps.” Without existence, take a nonempty domain
where Student is empty. The universal holds and the existential fails.

On two entities, Student and Sleeps each have four possible extensions.
Of the 16 interpretations, nine satisfy the universal. Four of those nine
have no students, independently of the extension of Sleeps. Adding the
existence premise leaves five premise models and no countermodels.

## Reproducibility and limits

For a fixed named domain of size n, u unary predicates and b binary predicates
give u × n + b × n² independent membership facts. All subsets of those
facts give 2^(u × n + b × n²) interpretations. Binary predicates include
self-pairs. The default cap is 65,536 interpretations. Oversized requests
raise an error before search begins. The code never silently truncates a
search. For a fixed finite monotonicity check, there are three choices per
entity for membership in a nested pair of sets and two choices for the
remaining set. Each position therefore takes 6^n checks, or 216 when n = 3.

| Question | Module | Verification |
| --- | --- | --- |
| Which premises have countermodels? | `semantics/inference.py` | `tests/test_inference.py` |
| Which derivations can be grouped? | `semantics/equivalence.py` | `tests/test_equivalence.py` |
| Which set expansions preserve truth? | `semantics/quantifiers.py` | `tests/test_monotonicity.py` |

These proofs and examples follow the project's study notes for Units 8–11.
The examples concern truth in constructed models. The tests do not measure
people's preferred interpretation of a sentence.
