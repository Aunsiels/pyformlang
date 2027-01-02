# pylint: disable=missing-module-docstring
# pylint: disable=missing-class-docstring
# pylint: disable=missing-function-docstring
from itertools import product

from pyformlang.cfg import CFG, Variable, Terminal
from pyformlang.cfg.cfg import NotParsableException
from pyformlang.cfg.recursive_decent_parser import RecursiveDecentParser
import pytest


@pytest.fixture
def parser():
    cfg = CFG.from_text("""
                E -> S + S
                E -> S * S
                S -> ( E )
                S -> int
            """)
    yield RecursiveDecentParser(cfg)


class TestRecursiveDecentParser:

    def test_creation(self, parser):
        assert parser is not None

    def test_get_parsing_tree(self, parser):
        assert parser.is_parsable(
            ["(", "int", "+", "(", "int", "*", "int", ")", ")"]
        )
        parse_tree = parser.get_parse_tree(
            ["(", "int", "+", "(", "int", "*", "int", ")", ")"])
        derivation = parse_tree.get_leftmost_derivation()
        assert derivation == \
            [[Variable("S")],
             [Terminal("("), Variable("E"), Terminal(")")],
             [Terminal("("), Variable("S"), Terminal("+"), Variable("S"),
              Terminal(")")],
             [Terminal("("), Terminal("int"), Terminal("+"), Variable("S"),
              Terminal(")")],
             [Terminal("("), Terminal("int"), Terminal("+"), Terminal("("),
              Variable("E"), Terminal(")"), Terminal(")")],
             [Terminal("("), Terminal("int"), Terminal("+"), Terminal("("),
              Variable("S"), Terminal("*"), Variable("S"), Terminal(")"),
              Terminal(")")],
             [Terminal("("), Terminal("int"), Terminal("+"), Terminal("("),
              Terminal("int"), Terminal("*"), Variable("S"), Terminal(")"),
              Terminal(")")],
             [Terminal("("), Terminal("int"), Terminal("+"), Terminal("("),
              Terminal("int"), Terminal("*"), Terminal("int"), Terminal(")"),
              Terminal(")")],
             ]

    def test_no_parse_tree(self, parser):
        with pytest.raises(NotParsableException):
            parser.get_parse_tree([")"])
        assert not (parser.is_parsable([")"]))

    def test_infinite_recursion(self):
        cfg = CFG.from_text("""
            S -> S E
        """)
        parser = RecursiveDecentParser(cfg)
        with pytest.raises(RecursionError):
            parser.is_parsable([")"])
        assert not parser.is_parsable([")"], left=False)

    def test_many_variables_no_match(self):
        # Used to try every way to share the digits between the variables
        cfg = CFG.from_text("S -> " + "D " * 30 + ";\nD -> 0 | 1")
        parser = RecursiveDecentParser(cfg)
        assert parser.is_parsable(["0", "1"] * 15 + [";"])
        assert not parser.is_parsable(["0", "1"] * 15)

    def test_long_word(self):
        cfg = CFG.from_text("S -> a S | b")
        parser = RecursiveDecentParser(cfg)
        assert parser.is_parsable(["a"] * 600 + ["b"])
        assert not parser.is_parsable(["a"] * 600)

    @pytest.mark.parametrize("left", [True, False])
    @pytest.mark.parametrize("text", [
        "S -> ( S ) S | epsilon",
        "S -> S a b | b",
        "S -> A b A a | a S b A\nA -> a A | epsilon",
        "S -> A a b A b a A\nA -> a A | b A | epsilon",
    ])
    def test_same_words_as_cfg(self, text, left):
        cfg = CFG.from_text(text)
        parser = RecursiveDecentParser(cfg)
        for size in range(8):
            for word in product(cfg.terminals, repeat=size):
                assert parser.is_parsable(word, left) == cfg.contains(word)

    @pytest.mark.parametrize("text, word", [
        ("S -> A a\nA -> A A", "b"),
        ("S -> A b A\nA -> A A", "a"),
        ("S -> a A a\nA -> A", "a"),
    ])
    def test_stop_when_terminals_do_not_fit(self, text, word):
        parser = RecursiveDecentParser(CFG.from_text(text))
        assert not parser.is_parsable([word])
        assert not parser.is_parsable([word], left=False)
