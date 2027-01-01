# Meaning vectors and evaluation

## Reproduce the experiment

From the repository root, activate the development environment and run

```bash
python -m pytest -q -W error
python -m examples.vector_demo
python -m examples.vector_demo --scenario teachers
python -m examples.evaluate_scope --output-dir results
```

The vector demos generate their formulas from English. The evaluation command
checks the book sentences against the original table. It writes one row per
world in [scope_predictions.csv](../results/scope_predictions.csv) and records
formulas, counts, any failures and the input digest in
[scope_metrics.json](../results/scope_metrics.json). The digest uses UTF-8
with normalized line endings. On a passing run the command also creates
[scope_explorer.html](../results/scope_explorer.html). Open the saved HTML in
a browser. It works offline. For regression checks, run the tests before
regenerating the checked-in reports or choose a fresh output directory.

## One coordinate per world

The only students are Alice and Bob. The only books are Atlas and Dune.
Each student reads neither, Atlas alone, Dune alone or both. Hold Alice's
choice fixed while cycling through Bob's four choices. These 16 worlds list
every possible subset of the four student–book pairs. The separate teacher
example uses Emma and David in place of the books and varies Admires.

For a closed formula φ, coordinate i is 1 exactly when φ is true in world i.
Each meaning vector keeps its ordered worlds and their probability weights.
The implementation rejects a combination if the order, identifiers, models
or normalized weights differ. Reordering every vector and its weights
together preserves probability.

| Proposition | W01–W04 | W05–W08 | W09–W12 | W13–W16 | True worlds |
| --- | --- | --- | --- | --- | --- |
| E · Each student reads at least one book | 0000 | 0111 | 0111 | 0111 | 9 |
| H · A single book is read by both students | 0000 | 0101 | 0011 | 0111 | 7 |
| C · Every student reads every book | 0000 | 0000 | 0000 | 0001 | 1 |
| E ∧ ¬H | 0000 | 0010 | 0100 | 0000 | 2 |

Negation flips a bit. Conjunction, disjunction, implication and biconditional
combine corresponding bits. The tests compare each operation against direct
interpretation of the corresponding first-order formula.

## Probability and surprisal

The demos assign each world probability 1/16 by design. The API also accepts
nonnegative integer or fractional weights keyed by world ID and normalizes
the total. For a proposition, sum the weights of the worlds in which it is
true. When conditioning on evidence, retain worlds satisfying the evidence
and divide the joint probability by the probability of the evidence.

| Quantity | Calculation | Result |
| --- | --- | --- |
| P(H) | 7 shared worlds among 16 | 7/16 |
| P(H given E) | 7 shared worlds among 9 with individual coverage | 7/9 |
| P(E given H) | 7 of 7 | 1 |
| P(C given H) | 1 of 7 | 1/7 |
| P(H given C) | 1 of 1 | 1 |

Surprisal is −log₂ p. The shared-book proposition has 1.1926 bits of
surprisal before conditioning and 0.3626 bits after conditioning on E.
The decrease is about 0.8301 bits. E still permits W07 and W10, where H
is false. The [witness proof](mathematical_proofs.md) establishes the other
direction of entailment independent of the choice of weights.

Zero-probability evidence raises `UndefinedConditionalError`. An impossible
target under positive-probability evidence has infinite surprisal. Probability
one under a chosen distribution cannot establish unrestricted logical validity.

## Evaluation protocol

The three sentence inputs have four expected meanings after applying the
explicit equivalence rules from Phase 4. The book sentence has two readings.
Each control sentence, “A student reads a book” and “Every student reads
every book”, has one group with two equivalent retrieval orders.

The parser sees the sentence. Model construction receives the four reading
facts. Only after generating predictions does the scorer compare logical
forms to the hand-built formulas and truth values to the labels. An exact
sentence match requires the expected meaning groups with no missing,
mismatched or extra groups. The 64 required checks count one matching
formula and truth judgment for each of four meanings in each of 16 worlds.
Missing predictions stay in the denominator. The score for extra groups is
reported separately through exact sentence matches.

A baseline reuses the surface reading whenever asked for the shared reading.
It scores 14/16 overall, but 0/2 in the two worlds where the readings differ.
The parser scores 16/16 and 2/2. These are controlled correctness checks on
examples used during development. They do not establish generalization to
unseen language, human interpretation preferences or reading times.

The surprisal computed here concerns a proposition over possible worlds.
A language model's word surprisal uses a distribution over possible next
tokens. Both use a negative base-two logarithm, with different events and
different sources of probability.

## Implementation map

| Component | Source | Checks |
| --- | --- | --- |
| Ordered models, exact probabilities, surprisal | `semantics/vectors.py` | `tests/test_vectors.py` |
| Book and teacher examples | `examples/vector_demo.py` | Vector patterns, alignment and conditional probabilities |
| Generated readings and baseline | `examples/evaluate_scope.py` | `tests/test_evaluation.py` |
| Offline report | `examples/scope_explorer.html.in` | Embedded predictions and reproducible export |

This implementation adapts the binary model-vector exercise from project
Units 12–13. For the mathematical background, see Venhuizen and Brouwer's
[2022 lecture on distributional formal semantics](https://www.coli.uni-saarland.de/courses/semantics-22/lectures/ST10-DFS1_Representations.pdf)
and Venhuizen, Hendriks, Crocker and Brouwer (2022),
[Distributional formal semantics](https://doi.org/10.1016/j.ic.2021.104763).
The fixed worlds, examples and diagnostics are specific to this project.
The implementation covers propositional truth vectors and explicit finite
distributions. It does not train a model or sample worlds.
