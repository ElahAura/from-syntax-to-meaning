# What distinguishes the two readings?

## Research question

When a controlled English grammar derives two orders of quantifier scope, which changes in a model make those orders disagree? The experiment separates three operations that can fail independently. The parser must construct the readings, the interpreter must evaluate each one, and the scoring procedure must retain every required case.

## Fixed inputs and manipulated facts

The domain contains Alice, Bob, Atlas and Dune. Student and Book have disjoint, fixed extensions with two members each. Only four ordered facts vary.

| Field | Fact when the field is 1 |
| --- | --- |
| `alice_atlas` | Alice reads Atlas |
| `alice_dune` | Alice reads Dune |
| `bob_atlas` | Bob reads Atlas |
| `bob_dune` | Bob reads Dune |

The [table](../data/scope_gold_16.csv) enumerates all 2⁴ combinations of those facts. For each student the sequence of choices is neither, Atlas, Dune, both. Bob's choice changes fastest. The same ordering is used for every [meaning vector](meaning_vectors.md). Other possible entity pairs in the full domain are held outside the reading relation.

## Reference meanings

Let A be the set of books Alice reads and B the set of books Bob reads. The following set operations give an independent way to check the truth labels without using the parser, logical formulas or model evaluator.

| Input sentence | Required meaning | Reference test | True worlds |
| --- | --- | --- | ---: |
| Every student reads a book. | Each | A and B are both nonempty | 9 |
| Every student reads a book. | Shared | A ∩ B is nonempty | 7 |
| Every student reads every book. | All pairs | A and B both contain both books | 1 |
| A student reads a book. | Any pair | A ∪ B is nonempty | 15 |

The expected formulas were written in [the first-order demonstration](../examples/scope_demo.py) before the English parser was introduced. The reference table also predates the parser. The [verification script](../scripts/verify_release.py) independently reconstructs the sets and checks all four labels and the contrast flag row by row.

## How the scores are computed

1. Parse each of the three English sentences. Preserve the derivation of each reading. For the two controls, merge orders only when the restricted exchange rules license a merge.
2. Generate truth vectors using the four facts in each world. The parser receives the sentence. The model builder receives only the reading pairs. The scorer does not use the truth labels to select a derivation.
3. Match each required reading by its retrieval role. Compare the generated formula with the reference using the [equivalence rules](../semantics/equivalence.py). An exact sentence requires all expected groups and no extras. The matcher is deliberately incomplete. For example, double negation can preserve all truth values without satisfying a matching rule.
4. For each of the 64 required cases, count success only if the formula matches and the predicted truth value agrees with the label. A missing reading costs all 16 of its cases. An unexpected extra group fails the sentence-level criterion. Each extra group leaves the denominator of required cases unchanged.
5. For the baseline, reuse the generated surface truth vector for the shared-book question. Compare both methods on all worlds, then separately on rows where the two reference answers differ. The diagnostic subset is defined by the reference labels before examining the systems' scores.

## Results and interpretation

The expected groups were recovered for all three sentences. All four meanings matched in all 16 worlds. Seven worlds make both readings of the main sentence true, seven make both false and two make only the surface reading true. A shared book is a witness for each student, so the fourth logical combination is impossible. [Proof P2](mathematical_proofs.md) gives the argument independently of the table.

The baseline is correct on 14 of 16 shared-book judgments because the readings coincide in those worlds. Its two errors occur exactly where different predictions are required. The inverse reading is correct on both. Adding just one fact to W07 gives W08. Bob now reads Atlas and Dune, so the inverse reading changes to true while the surface reading stays true.

| Check | Outcome | What it measures |
| --- | ---: | --- |
| Exact meaning groups | 3/3 sentences | Generation under the stated matching rules |
| Required formula and truth checks | 64/64 | Four required meanings, each evaluated 16 times |
| Shared reading on W07 and W10 | 2/2 | Retention of the scope distinction |
| Surface-only baseline on W07 and W10 | 0/2 | Cost of collapsing the two readings |

## What the results leave open

These are exhaustive checks of four relation facts in a fixed toy setting. The same grammar, vocabulary and worlds guided development. The 64 checks share sentences and worlds. Treating them as 64 independent linguistic observations would overstate the evidence.

The experiment leaves open how the parser behaves on new constructions, how humans choose between readings and how a learned model represents scope. The teacher example renames the same relation structure. It checks consistency and contributes no independent linguistic sample. Surprisal is computed from assigned world probabilities. A study of human processing would require separate behavioral measurements and an explicit linking hypothesis.

## Inspecting an error

Run `python -m examples.evaluate_scope --output-dir review` in a fresh output directory. The JSON includes sentence-level errors and the expected and observed formula, truth value and world ID for each failed required case. The flag `generation` marks a missing or unmatched formula. The flag `evaluation` marks disagreement after a formula matched. Recheck the reference formula in the same model to distinguish an interpretation problem from a bad label.

The [evaluation tests](../tests/test_evaluation.py) deliberately remove a reading, add an extra reading and change a reference label. Changing an answer changes the score while leaving the predictions unchanged. The [scope tests](../tests/test_scope.py) check the W07–W08 intervention and invariance to consistent renaming of a bound variable.
