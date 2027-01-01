# Academic foundations and implementation choices

This map identifies the sources behind the project and the files in which the ideas can be inspected. The labels in square brackets correspond to entries in the [BibTeX bibliography](../references.bib). The specific editions matter because the course pages and book drafts span several years.

The [2021 Semantic Theory overview](https://www.coli.uni-saarland.de/courses/semantics-21/contents/) by Venhuizen and Brouwer [bib:saarland2021] provided a study framework. The project follows selected topics from public materials. It carries no course credit or institutional endorsement. Later lecture editions are identified separately.

## Foundations

### Sets, relations and finite models

Lehman, Leighton and Meyer, [Mathematics for Computer Science](https://ocw.mit.edu/courses/6-042j-mathematics-for-computer-science-spring-2015/mit6_042js15_textbook.pdf), 2015 revision, §§4.1–4.5 [bib:lehman2015]. Venhuizen and Brouwer, [Predicate Logic](https://www.coli.uni-saarland.de/courses/semantics-21/lectures/ST01-Predicate_Logic.pdf), 2021, week 1 [bib:predicate2021].

- **Application.** [Model](../semantics/model.py) represents individuals by names, unary predicates by sets and binary predicates by sets of ordered pairs. The domain is finite and nonempty.
- **Check.** [Atomic tests](../tests/test_model.py) distinguish a reversed pair, a self-pair, an empty extension and an undefined predicate. These choices fix how the program reports unsupported input.

### Satisfaction, binding and inference

Burchardt, Walter, Koller, Kohlhase, Blackburn and Bos, [Computational Semantics](https://www.coli.uni-saarland.de/projects/milca/courses/comsem/pspdf/main.pdf), §§1.1–1.3, 2.1 and 3.4 [bib:burchardt2002]. See also the [satisfaction definition](https://www.coli.uni-saarland.de/projects/milca/courses/comsem/html/node16.html).

- **Application.** The [interpreter](../semantics/interpreter.py) evaluates formulas under an assignment. The [inference module](../semantics/inference.py) searches finite interpretations for premises that hold with a false conclusion.
- **Check.** [Shadowing tests](../tests/test_interpreter.py) verify that an inner binding leaves an outer assignment intact. [Countermodel tests](../tests/test_inference.py) reconstruct the empty-student case. [Proof P5](mathematical_proofs.md) shows why an existence premise changes the inference.
- **Boundary.** The Python code implements bounded enumeration. It uses neither a Prolog runtime nor a tableaux prover.

## From sentence structure to meaning

### Constituency parsing

Jurafsky and Martin, [Context-Free Grammars and Constituency Parsing](https://web.stanford.edu/~jurafsky/slp3/19.pdf), August 19, 2026 draft, §19.6 [bib:jurafsky2026].

The [parser](../semantics/parser.py) builds a bottom-up CKY chart with explicit unary closure and packed backpointers. The [parse tests](../tests/test_parser.py) keep two attachments for “Alice sees a student near Bob.” The grammar has a hand-specified vocabulary and no estimated rule probabilities.

### Functional application and capture avoidance

Venhuizen and Brouwer, [Typed Lambda Calculus](https://www.coli.uni-saarland.de/courses/semantics-22/lectures/ST03-LambdaCalculus.pdf), 2022, week 3, slides 2–4 and 8–10 [bib:lambda2022].

[Typed terms](../semantics/calculus.py) implement function application, abstraction and beta reduction. [Composition](../semantics/composition.py) uses these operations to combine constituents. The [calculus tests](../tests/test_calculus.py) preserve subject–object order and require free y to remain free when reducing (λx.λy.Admires(x,y))(y). The type system covers the fragment's entity, truth and function types.

### Quantifier meanings and monotonicity

Venhuizen and Brouwer, [Generalised Quantifiers](https://www.coli.uni-saarland.de/courses/semantics-21/lectures/ST06-Quantifiers.pdf), 2021, week 6, slides 3–4 and 29–31 [bib:quantifiers2021].

The [set operations](../semantics/quantifiers.py) and [monotonicity tests](../tests/test_monotonicity.py) check both argument positions, conservativity and agreement with the parser for supported determiners. The strict-majority extension for *most* handles ties and an empty restriction explicitly. See [proof P1](mathematical_proofs.md).

### Storage, retrieval and scope

Pinkal and Thater, [Cooper Storage](https://www.coli.uni-saarland.de/courses/semantics-10/lectures/2010-05-04.pdf), 2010, lecture 4, slides 2–4 [bib:pinkal2010]. The running example “Every student reads a book” also appears in this lecture. Esipova, Theiler and Champollion, [Quantifiers](https://bpb-us-e1.wpmucdn.com/wp.nyu.edu/dist/0/10199/files/2020/03/13-lecture-quant-part2.pdf), §§1.1–1.2 [bib:esipovaQuantifiers], give a useful comparison using quantifier raising.

The [retrieval procedure](../semantics/composition.py) stores two quantified arguments and constructs two scope orders for a direct transitive clause. The [composition tests](../tests/test_composition.py) compare both with the earlier formulas and check a second sentence with a reversed entailment direction. The program uses a restricted store. It does not implement syntactic movement, nested storage or scope islands.

## Comparison and evaluation

### Equivalent readings

Koller and Thater, [An Improved Redundancy Elimination Algorithm for Underspecified Representations](https://aclanthology.org/P06-1052/), 2006, §§1, 3–4 [bib:koller2006].

This paper motivates the distinction between a derivation and a distinct meaning. The project [groups generated readings](../semantics/equivalence.py) after enumeration using binder comparison and two restricted exchange rules. Koller and Thater work on underspecified representations before enumeration. The [tests](../tests/test_equivalence.py) retain both derivations, and [proofs P3–P4](mathematical_proofs.md) justify the project's exchange rules.

### Meaning vectors and conditional information

Venhuizen and Brouwer, [Distributional Formal Semantics](https://www.coli.uni-saarland.de/courses/semantics-22/lectures/ST10-DFS1_Representations.pdf), 2022, week 10, slides 13 and 17–19 [bib:dfsSlides2022]. Venhuizen, Hendriks, Crocker and Brouwer, [Distributional formal semantics](https://hbrouwer.github.io/papers/Venhuizen2022DistributionalFormal.pdf), 2022, §2 and equation 13 [bib:venhuizen2022].

[Meaning vectors](../semantics/vectors.py) retain the ordered models and their weights. [Vector tests](../tests/test_vectors.py) check direct evaluation, alignment, reordering, zero-probability evidence and exact fractions. The project exhaustively enumerates a small set of worlds, uses base-two logarithms and does not learn incremental representations. The [worked example](meaning_vectors.md) gives the calculation.

### Diagnostic testing and research limits

Ribeiro, Wu, Guestrin and Singh, [Beyond Accuracy](https://aclanthology.org/2020.acl-main.442/), 2020, §2.2 [bib:ribeiro2020], motivates testing specific behaviors. [Scope tests](../tests/test_scope.py) check reference facts, invariance to variable renaming and a directional change between W07 and W08. The suite implements those checks directly in pytest. The [evaluation tests](../tests/test_evaluation.py) check missing and extra readings and label independence.

Kamath, Schuster, Vajjala and Reddy, [Scope Ambiguities in Large Language Models](https://aclanthology.org/2024.tacl-1.41/), 2024 [bib:kamath2024], provide related work on scope and interpretation preferences. The present [experiment](experiment.md) tests truth conditions. It uses no language-model predictions, participant responses or external evaluation corpus.

## Provenance

The controlled grammar, choice of W01–W16, labels, single-reading baseline and figures are teaching and engineering choices made for this project. The reference table was prepared before the parser implementation. An independent set calculation checks the labels again at release time. The examples are adapted from formal semantics exercises and use standard linguistic constructions.

The cited teaching materials and research articles are intellectual sources. The repository contains links and bibliographic records, with no redistributed lecture slides or research papers.
