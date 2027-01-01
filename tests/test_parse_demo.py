import sys

import pytest

from examples import check_parser, parse_demo


@pytest.mark.parametrize(
    "sentence, message",
    [
        ("Alice dances.", "UnknownWordError"),
        ("Alice Emma admires.", "ParseError"),
        ("Alice sleeps.", "UnknownPredicateError"),
        ("Emma reads a book.", "UnknownEntityError"),
    ],
)
def test_invalid_query_is_not_reported_as_false(monkeypatch, capsys, sentence, message):
    monkeypatch.setattr(sys, "argv", ["parse_demo", sentence, "--world", "W07"])
    with pytest.raises(SystemExit) as exc:
        parse_demo.main()
    assert exc.value.code == 2
    captured = capsys.readouterr()
    assert message in captured.err
    assert "Truth:" not in captured.out


def test_trace_and_w07(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["parse_demo", "--trace", "--world", "W07"])
    parse_demo.main()
    output = capsys.readouterr().out
    assert "Trees: 1 | Readings: 2" in output
    assert output.count("S[0,5)") == 1
    assert output.count("Retrieve o") == 2
    assert output.index("Truth: True") < output.index("Truth: False")


def test_generated_forms_benchmark(capsys):
    check_parser.main()
    output = capsys.readouterr().out
    assert output.count("16/16 correct") == 2
    assert "W07, W10" in output
