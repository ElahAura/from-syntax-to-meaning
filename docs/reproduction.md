# Reproducing the project

## Environment

The reference environment is CPython 3.14.2 with pytest 9.2.0. The source uses Python 3.12 type aliases. The release checks were also run on CPython 3.12.16. The parser and demonstrations use the standard library. The [pinned development requirements](../requirements-dev.txt) install the test runner and its dependencies. No model downloads, API keys or external datasets are needed.

Use a fresh clone or unpack a source archive and enter the directory containing this README. Record the Git revision with `git rev-parse HEAD` if using a clone. The initial experimental baseline was committed at `e879627`. Use a revision that also contains the release scripts for the checks below.

### Linux, macOS and Codespaces

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pip check
python scripts/verify_release.py
```

On a system where the interpreter is called `python3`, use it on the first line.

### Windows PowerShell

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts\verify_release.py
```

Use the version selector corresponding to the installed interpreter. These commands call the virtual environment directly.

## What the verifier checks

The [verification script](../scripts/verify_release.py) needs no network connection after setup. It reconstructs the ordered input facts and truth labels with set operations, checks local documentation links and bibliography keys, runs pytest with warnings treated as errors, and exercises the command-line demonstrations. It regenerates the JSON, CSV and HTML in a temporary directory and compares them as UTF-8 text with normalized line endings. It also reconstructs the [README diagram](scope_contrast.svg) from the regenerated predictions.

The expected run has 303 passing tests, three exact sets of readings, 64 matching required cases and the two contrast worlds W07 and W10. It ends with `Release verification passed.` The test count describes this version. The verifier checks test success rather than assuming a fixed number of tests. External links are documented in the [source map](source_mapping.md) and are excluded from the offline check.

## Inspect individual stages

| Purpose | Command |
| --- | --- |
| Evaluate named entities and ordered pairs | `python -m examples.atomic_demo` |
| Check the hand-built formulas | `python -m examples.scope_demo` |
| Trace the generated readings | `python -m examples.parse_demo "Every student reads a book." --world W07 --trace` |
| Compare with the neighboring world | `python -m examples.parse_demo "Every student reads a book." --world W08` |
| Compare two prepositional phrase attachments | `python -m examples.parse_demo "Alice sees a student near Bob."` |
| Check the two raw scope orders for the main sentence | `python -m examples.check_parser` |
| Inspect countermodels and grouping rules | `python -m examples.inference_demo` |
| Check monotonicity on a three-entity domain | `python -m examples.quantifier_demo` |
| Inspect weighted meaning vectors | `python -m examples.vector_demo` |
| Repeat the structure with teachers | `python -m examples.vector_demo --scenario teachers` |
| Score all three sentences and export a new run | `python -m examples.evaluate_scope --output-dir review` |

A fresh output directory prevents confusion with older reports. If scoring fails, inspect the new metrics and predictions. The explorer is generated only on success. To update the committed reports intentionally, use `--output-dir results` and then run `python scripts/scope_figure.py`. Inspect the changes to the reference table and the reports separately. Preserve the reference labels when evaluating changes to the parser.

## Interpreting discrepancies

- If the label check fails, examine the world ID, the four input columns and the original labels in [the reference table](../data/scope_gold_16.csv).
- If the hand-built formulas pass but generated forms differ, use the trace to inspect type checking, argument order and quantifier retrieval.
- If a reference formula also yields the wrong truth value, check the predicate extensions, assignments and variable binding.
- If tests pass but snapshots differ, compare the newly exported files against [the recorded results](../results/scope_metrics.json). Each report identifies its input by a SHA-256 digest of the UTF-8 table with normalized line endings.

The protocol is deterministic. The order of worlds is explicit and the evaluation samples no observations. Computation times can differ between machines.
