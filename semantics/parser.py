"""A small CKY parser. Grammar rules are binary or acyclic unary rules."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from typing import NamedTuple


class ParseError(ValueError):
    """Input outside the controlled grammar."""


class UnknownWordError(ParseError):
    """The tokenizer accepted a word absent from the lexicon."""


WORDS = {
    "Name": ("alice", "bob", "emma", "david", "atlas", "dune"),
    "N": ("student", "teacher", "book"),
    "Det": ("every", "a", "some", "no"),
    "IV": ("sleeps", "smiles"),
    "TV": ("admires", "sees", "reads"),
    "P": ("near",),
}
LEXICON = {word: cat for cat, words in WORDS.items() for word in words}
UNARY = {"Name": "NP", "IV": "VP"}
BINARY = (
    ("S", "NP", "VP"),
    ("NP", "Det", "N"),
    ("VP", "TV", "NP"),
    ("PP", "P", "Name"),
    ("N", "N", "PP"),
    ("VP", "VP", "PP"),
)


class Item(NamedTuple):
    category: str
    start: int
    end: int

    def __str__(self) -> str:
        return f"{self.category}[{self.start},{self.end})"


@dataclass(frozen=True, slots=True)
class Tree:
    item: Item
    children: tuple[Tree, ...] = ()
    word: str = ""

    @property
    def category(self) -> str:
        return self.item.category

    @property
    def rule(self) -> str:
        rhs = self.word or " ".join(c.category for c in self.children)
        return f"{self.category} → {rhs}"

    def brackets(self) -> str:
        body = self.word or " ".join(c.brackets() for c in self.children)
        return f"({self.category} {body})"


type Edge = tuple[Item, ...]


@dataclass(frozen=True, slots=True)
class Forest:
    tokens: tuple[str, ...]
    edges: dict[Item, tuple[Edge, ...]]

    @property
    def root(self) -> Item:
        return Item("S", 0, len(self.tokens))

    def trees(self, item: Item | None = None) -> Iterator[Tree]:
        """Expand alternatives lazily. Each edge points to zero, one or two items."""
        item = self.root if item is None else item
        for edge in self.edges[item]:
            if not edge:
                yield Tree(item, word=self.tokens[item.start])
            elif len(edge) == 1:
                for child in self.trees(edge[0]):
                    yield Tree(item, (child,))
            else:
                for left in self.trees(edge[0]):
                    for right in self.trees(edge[1]):
                        yield Tree(item, (left, right))


def tokenize(sentence: str) -> tuple[str, ...]:
    text = sentence.strip()
    if not re.fullmatch(r"[A-Za-z]+(?:\s+[A-Za-z]+)*\.?", text):
        raise ParseError("Use words separated by spaces and at most one final period.")
    tokens = tuple(text.removesuffix(".").lower().split())
    for index, word in enumerate(tokens):
        if word not in LEXICON:
            raise UnknownWordError(f"Unknown word {word!r} at position {index + 1}.")
    return tokens


def parse(sentence: str) -> Forest:
    """Build the chart over half-open spans, sharing subtrees by item."""
    tokens = tokenize(sentence)
    chart: dict[Item, list[Edge]] = defaultdict(list)

    def add(item: Item, edge: Edge) -> None:
        new_item = item not in chart
        chart[item].append(edge)
        # Once a child item exists, its unary parent already sees any new
        # backpointers added to the child. No second unary edge is needed.
        if new_item and item.category in UNARY:
            add(Item(UNARY[item.category], item.start, item.end), (item,))

    for i, token in enumerate(tokens):
        add(Item(LEXICON[token], i, i + 1), ())

    n = len(tokens)
    for width in range(2, n + 1):
        for i in range(n - width + 1):
            j = i + width
            for k in range(i + 1, j):
                for parent, left, right in BINARY:
                    a, b = Item(left, i, k), Item(right, k, j)
                    if a in chart and b in chart:
                        add(Item(parent, i, j), (a, b))

    if Item("S", 0, n) not in chart:
        raise ParseError("Known words, but no S covers the complete input.")
    return Forest(tokens, {item: tuple(edges) for item, edges in chart.items()})
