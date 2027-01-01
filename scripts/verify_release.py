"""Run from a checkout. No network access or writes to tracked files are needed."""

import csv
import os
import platform
import re
import subprocess
import sys
from importlib.metadata import version
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from scope_figure import ROOT, figure


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"Verification failed: {message}")


def run(*args: str, quiet: bool = False) -> None:
    result = subprocess.run(
        [sys.executable, "-B", "-W", "error", "-m", *args],
        check=False,
        cwd=ROOT,
        env={**os.environ, "PYTHONUTF8": "1"},
        capture_output=quiet,
        text=True,
        encoding="utf-8",
    )
    if result.returncode:
        if quiet:
            print(result.stdout, result.stderr, file=sys.stderr)
        raise SystemExit(f"Failed: python -m {' '.join(args)}")


def check_labels(path: Path) -> None:
    """Derive the expected labels using sets alone, independently of the parser."""
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    choices = (set(), {"Atlas"}, {"Dune"}, {"Atlas", "Dune"})
    require(len(rows) == 16, "Expected all 16 worlds.")
    for index, (row, (alice, bob)) in enumerate(
        zip(rows, product(choices, repeat=2), strict=True), 1
    ):
        key = f"W{index:02d}"
        require(row["world_id"] == key, f"Expected {key}.")
        facts = [int(book in books) for books in (alice, bob) for book in ("Atlas", "Dune")]
        fields = ("alice_atlas", "alice_dune", "bob_atlas", "bob_dune")
        require(
            [row[f] for f in fields] == list(map(str, facts)), f"Wrong input facts in {key}."
        )
        each, shared = bool(alice and bob), bool(alice & bob)
        labels = {
            "gold_each": each,
            "gold_shared": shared,
            "gold_all_pairs": len(alice & bob) == 2,
            "gold_any_pair": bool(alice | bob),
            "distinguishes_scope": each != shared,
        }
        for field, value in labels.items():
            require(row[field] == str(int(value)), f"Wrong {field} label in {key}.")
    print(
        "Reference table verified independently: 16 worlds, 64 truth labels, 16 contrast flags."
    )


def check_documentation() -> None:
    documents = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]
    count = 0
    for page in documents:
        links = re.findall(r"\]\(([^)\s]+)\)", page.read_text(encoding="utf-8"))
        for link in links:
            if link.startswith(("https://", "http://", "#")):
                continue
            path = (page.parent / link.split("#")[0]).resolve()
            require(
                path.is_relative_to(ROOT) and path.is_file(),
                f"Broken link in {page.name}: {link}",
            )
            count += 1
    bibliography = (ROOT / "references.bib").read_text(encoding="utf-8")
    keys = re.findall(r"^@\w+\{([^,]+),", bibliography, flags=re.MULTILINE)
    mapped = re.findall(
        r"\[bib:([\w-]+)\]", (ROOT / "docs/source_mapping.md").read_text(encoding="utf-8")
    )
    require(
        bool(keys) and len(keys) == len(set(keys)), "Empty bibliography or duplicate key."
    )
    require(
        set(keys) == set(mapped), f"Unmatched bibliography keys: {set(keys) ^ set(mapped)}"
    )
    print(f"Documentation checked: {count} local links, {len(keys)} bibliography keys.")


def check_exports() -> None:
    with TemporaryDirectory(prefix="syntax-reproduction-") as name:
        temp = Path(name)
        run("examples.evaluate_scope", "--output-dir", name)
        for file in ("scope_metrics.json", "scope_predictions.csv", "scope_explorer.html"):
            generated = (temp / file).read_text(encoding="utf-8")
            stored = (ROOT / "results" / file).read_text(encoding="utf-8")
            require(generated == stored, f"Output differs from results/{file}.")
        require(
            figure(temp / "scope_predictions.csv")
            == (ROOT / "docs/scope_contrast.svg").read_text(encoding="utf-8"),
            "README figure differs from regenerated predictions.",
        )
    print("All three result files and the scope figure reproduced.")


def main() -> None:
    require(sys.version_info >= (3, 12), "Use Python 3.12 or newer.")
    print(f"Python {platform.python_version()} / pytest {version('pytest')}", flush=True)
    check_labels(ROOT / "data/scope_gold_16.csv")
    check_documentation()
    sys.stdout.flush()
    run("pytest", "-q", "-W", "error", "-p", "no:cacheprovider")
    run("examples.check_parser")
    for module in (
        "atomic_demo",
        "scope_demo",
        "inference_demo",
        "quantifier_demo",
        "vector_demo",
    ):
        run(f"examples.{module}", quiet=True)
    run("examples.vector_demo", "--scenario", "teachers", quiet=True)
    run(
        "examples.parse_demo",
        "Every student reads a book.",
        "--world",
        "W07",
        "--trace",
        quiet=True,
    )
    run("examples.parse_demo", "Every student reads a book.", "--world", "W08", quiet=True)
    run("examples.parse_demo", "Alice sees a student near Bob.", quiet=True)
    check_exports()
    print("Release verification passed.")


if __name__ == "__main__":
    main()
