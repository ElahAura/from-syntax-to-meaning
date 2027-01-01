# From an English sentence to a truth value

The parser accepts a small, explicit English grammar. A sentence can yield several
trees. Each tree can yield one or more scope orders. Each closed formula is evaluated
separately in a model supplied by the caller.

## Reproduce the main result

Run these commands at the repository root with the development environment active.

```bash
python -m pytest -q -W error
python -m examples.check_parser
python -m examples.parse_demo "Every student reads a book." --world W07 --trace
python -m examples.parse_demo "Every student reads a book." --world W08
python -m examples.parse_demo "Alice sees a student near Bob."
```

In W07 Alice reads Atlas and Bob reads Dune. In W08 Bob also reads Atlas.
Only one input fact changes. Both worlds have the same syntax and logical forms.

| Reading | W07 | W08 |
| --- | --- | --- |
| Each student reads at least one book | True | True |
| Some single book is read by every student | False | True |

The benchmark in `examples/check_parser.py` expects one tree and two generated
formulas. It checks them against the independently written Phase 2 formulas.
It evaluates the generated formulas on the four input columns from
`data/scope_gold_16.csv` before comparing the results with the reference labels.
Both readings must match 16 of 16 answers, with different truth values in W07
and W10. The benchmark checks the exact binder names as well as the formula
structure. The separate lambda calculus tests compare bound names up to
alpha equivalence.

## Follow a derivation

1. **Recognize constituents.** In `semantics/parser.py`, a bottom-up CKY chart
   stores a category and a half-open token span for each item. For the book
   sentence, NP[0,2) and VP[2,5) combine into S[0,5). Each chart item keeps
   its alternative backpointers. Expanding the forest yields the trees.
2. **Assign meanings.** In `semantics/calculus.py`, e is the entity type and
   t is the truth type. Function application checks its argument type. Reduction
   renames bound variables when substitution could otherwise capture a free one.
3. **Compose.** In `semantics/composition.py`, the transitive verb has the
   meaning λy.λx.Reads(x,y). It takes an object before a subject. The final
   predicate retains subject–object order. Names have type e. A determiner
   combines with a noun to form a quantified noun phrase of type (e → t) → t.
4. **Resolve scope.** For a direct transitive clause with two quantified noun
   phrases, store the subject and object meanings. Use placeholders s and o
   in Reads(s,o). Retrieve the object first for surface scope. Retrieve the
   subject first for inverse scope. The last quantifier retrieved is outermost.
5. **Check truth.** Convert a closed expression of type t into a Phase 2
   formula. The interpreter checks that formula against the selected world.
   An undefined word, a failed parse and a missing interpretation are errors.

The trace includes the intermediate open expression Reads(s,o). Only the closed
result is sent to the interpreter.

## Grammar and vocabulary

| Category | Entries or rules |
| --- | --- |
| Name | Alice, Bob, Emma, David, Atlas, Dune |
| N | student, teacher, book, or N PP |
| Det | every, a, some, no |
| IV | sleeps, smiles |
| TV | admires, sees, reads |
| P | near |
| PP | P Name |
| NP | Name or Det N |
| VP | IV, TV NP or VP PP |
| S | NP VP |

Case and whitespace are normalized. A final period is optional. Only the listed
words and inflections are supported. The grammar does not enforce real-world
selectional preferences. For example, it can parse “Atlas smiles.”

The default classroom is specified in `examples/parse_demo.py`. The option
`--world W07` selects a smaller model containing Alice, Bob, Atlas, Dune and the
predicates Student, Book and Reads. Use the classroom for verbs such as sees.

## Two different sources of ambiguity

“Every student reads a book” has one tree. Its two interpretations come from
quantifier retrieval. In contrast, “Alice sees a student near Bob” has two trees.
One attaches the phrase to the noun, requiring the student to be near Bob.
The other attaches it to the verb phrase. This fragment interprets that
attachment as requiring Alice to be near Bob. The classroom makes the first
false and the second true. This is an explicit modeling convention for near.

The two-order rule applies only to a direct TV NP verb phrase with two
quantified arguments. With an outer VP attachment the interpreter composes
the object locally. Two retrieval orders can have equivalent meanings, as with
two existentials. The current output keeps both. It ranks neither.

## Tests and study background

| Study topic | Implementation | Check |
| --- | --- | --- |
| Units 3–4, chart parsing | `semantics/parser.py` | `tests/test_parser.py` |
| Unit 6, typed terms and substitution | `semantics/calculus.py` | `tests/test_calculus.py` |
| Units 7–9, composition and retrieval | `semantics/composition.py` | `tests/test_composition.py` |
| Unit 13, controlled evaluation | `examples/check_parser.py` | `tests/test_parse_demo.py` |

The running sentence also appears in Pinkal and Thater's 2010 lecture on
Cooper storage. The [source map](source_mapping.md) identifies the relevant
slides and describes the project's restricted retrieval procedure.
The tests cover a controlled fragment and constructed worlds. They establish
no human reading preferences or general English parsing accuracy.
