import pytest

from semantics.parser import Item, ParseError, UnknownWordError, parse, tokenize


def test_normalization():
    assert tokenize("  ALICE    sees\tBob.  ") == ("alice", "sees", "bob")


@pytest.mark.parametrize(
    "sentence",
    [
        "",
        "   ",
        ".",
        "Alice!",
        "Bob sleeps..",
        "Alice,sleeps",
        "Alice sees Bob. Bob smiles.",
        "Alice",
        "Teacher sleeps",
        "Alice sees",
        "Reads Alice Bob",
        "Bob sleeps Alice",
        "Every student",
        "Alice sees every",
        "Alice near Bob sleeps",
        "Alice sleeps near a student",
    ],
)
def test_invalid_input(sentence):
    with pytest.raises(ParseError) as err:
        parse(sentence)
    assert not isinstance(err.value, UnknownWordError)


def test_unknown_word_is_separate_from_bad_word_order():
    with pytest.raises(UnknownWordError, match="dances.*position 2"):
        parse("Emma dances.")


def test_complete_span_and_unary_closure():
    forest = parse("Alice sleeps.")
    assert forest.root == Item("S", 0, 2)
    assert forest.edges[Item("NP", 0, 1)] == ((Item("Name", 0, 1),),)
    assert forest.edges[Item("VP", 1, 2)] == ((Item("IV", 1, 2),),)
    assert next(forest.trees()).brackets() == "(S (NP (Name alice)) (VP (IV sleeps)))"


def test_scope_sentence_has_one_tree():
    forest = parse("Every student reads a book.")
    assert str(forest.root) == "S[0,5)"
    assert forest.edges[forest.root] == ((Item("NP", 0, 2), Item("VP", 2, 5)),)
    assert len(tuple(forest.trees())) == 1


def test_shared_backpointers_keep_both_attachments():
    forest = parse("Alice sees a student near Bob.")
    assert len(forest.edges[forest.root]) == 1
    assert len(forest.edges[Item("VP", 1, 6)]) == 2
    trees = tuple(forest.trees())
    assert len(trees) == 2
    assert {tree.children[1].rule for tree in trees} == {"VP → TV NP", "VP → VP PP"}
    assert len({tree.brackets() for tree in trees}) == 2


def test_two_prepositional_phrases_reuse_subtrees():
    forest = parse("Alice sees a student near Bob near Emma.")
    assert len(tuple(forest.trees())) == 3


def test_repeated_parse_is_deterministic():
    s = "Alice sees a book near Emma."
    assert tuple(parse(s).trees()) == tuple(parse(s).trees())
