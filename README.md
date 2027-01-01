# From Syntax to Meaning

**A compositional semantic parser and logical interpreter for controlled English**

> Every student reads a book.

Does that guarantee there is one book that every student reads? Suppose Alice reads *Atlas* and Bob reads *Dune*. Each student reads a book, yet they have no book in common. Give Bob *Atlas* as well, and both interpretations become true.

![Two finite worlds. In W07 Alice reads Atlas and Bob reads Dune. In W08 Bob also reads Atlas, making the shared-book reading true.](docs/scope_contrast.svg)

This project asks **how a grammar and a lexicon can derive competing meanings, and which models distinguish them**. It takes a sentence through a chart parser, typed semantic composition and first-order interpretation. The same syntax tree can yield two scope orders. Different orders can also express the same truth conditions.

[Grammar and derivations](docs/compositional_parser.md) · [Proofs and countermodels](docs/mathematical_proofs.md) · [Experiment](docs/experiment.md) · [Academic sources](docs/source_mapping.md)

## Run the example

Use Python 3.12 or newer from the repository root. Parsing and interpretation use the standard library.

```bash
python -m examples.parse_demo "Every student reads a book." --world W07 --trace
python -m examples.parse_demo "Every student reads a book." --world W08
```

The trace shows the type and meaning of each constituent. The object combines with the verb first, but the predicate keeps the order `Reads(student, book)`. The last quantifier retrieved takes widest scope.

| Reading | Logical form | W07 | W08 |
| --- | --- | --- | --- |
| Each student has a book, possibly a different one | ∀x.(Student(x) → ∃y.(Book(y) ∧ Reads(x,y))) | True | True |
| At least one book is shared by all students | ∃y.(Book(y) ∧ ∀x.(Student(x) → Reads(x,y))) | False | True |

For a different source of ambiguity, run `python -m examples.parse_demo "Alice sees a student near Bob."` The parser returns two trees. In this fragment, “near Bob” can describe the student or locate Alice.

## What the experiment shows

Two students and two books give four possible reading pairs and 16 possible relations. **Only W07 and W10 distinguish the two readings.** A shortcut that answers every shared-book query with the surface reading gets 14 cases right and misses both decisive ones.

| How the shared-book question is answered | All worlds | Worlds where the readings differ |
| --- | ---: | ---: |
| Reuse the surface reading | 14/16 | 0/2 |
| Evaluate the inverse reading | 16/16 | 2/2 |

The parser recovered the expected meaning groups for three sentences. The two controls use two existential or two universal quantifiers. Each control has two derivations and one justified equivalence group. That leaves four required meanings across 16 worlds, for **64/64 matching formula and truth checks**. These are checks on constructed examples used during development. They do not estimate accuracy on unrestricted English.

With uniform weights, the probability that the students share a book rises from 7/16 to 7/9 given that each reads a book. The corresponding decrease in surprisal is 0.8301 bits. The probability concerns the model's propositions. The experiment contains no human reading times or interpretation preferences.

[Reference table](data/scope_gold_16.csv) · [Predictions](results/scope_predictions.csv) · [Metrics](results/scope_metrics.json) · [Offline explorer](results/scope_explorer.html)

To use the explorer, open the local HTML file in a browser. On GitHub, download the raw file first. Select W07 and toggle Bob's *Atlas* button.

## Reproduce the results

In a new checkout, run the following on Linux, macOS or GitHub Codespaces.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/verify_release.py
```

The verifier runs the test suite, checks the reference labels with direct set operations, regenerates the exports and diagram in memory or temporary storage, and checks the local documentation links. The [reproduction guide](docs/reproduction.md) includes Windows instructions and individual commands.

## Explore the implementation

| Question | Implementation | Worked example |
| --- | --- | --- |
| How does a relation give an atomic sentence a truth value? | [Finite models](semantics/model.py) | [Ordered pairs and empty predicates](docs/finite_models.md) |
| Where are variables bound? | [Formulas](semantics/logic.py) and [interpreter](semantics/interpreter.py) | [Assignments and shadowing](docs/first_order_logic.md) |
| How can one sentence have several parses or meanings? | [Chart parser](semantics/parser.py), [typed terms](semantics/calculus.py) and [composition](semantics/composition.py) | [Derivation and grammar](docs/compositional_parser.md) |
| When do different derivations agree? | [Equivalence](semantics/equivalence.py), [inference](semantics/inference.py) and [quantifiers](semantics/quantifiers.py) | [Proofs and counterexamples](docs/mathematical_proofs.md) |
| How do truth values become probabilities? | [Meaning vectors](semantics/vectors.py) and [evaluation](examples/evaluate_scope.py) | [Conditioning and surprisal](docs/meaning_vectors.md) |

## Scope and provenance

The grammar uses a fixed lexicon and explicit composition rules. The two-order procedure covers direct transitive clauses with two quantified arguments. The set API also supports strict-majority *most*. The parser does not rank readings. The search procedure can refute an entailment with one countermodel. Exhausting a finite collection alone cannot prove an unrestricted entailment.

This independent study project draws on public teaching materials and published research. The running sentence appears in Pinkal and Thater's [Cooper Storage lecture](https://www.coli.uni-saarland.de/courses/semantics-10/lectures/2010-05-04.pdf). The two-student, two-book table and the comparisons above were constructed for this project. See the [source map](docs/source_mapping.md) and [BibTeX bibliography](references.bib) for the distinction between background reading, adaptations and project-specific choices.
