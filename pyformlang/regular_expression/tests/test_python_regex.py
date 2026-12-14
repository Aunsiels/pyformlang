"""
Testing python regex parsing
"""
import re

import pytest

from pyformlang.regular_expression import MisformedRegexError
from pyformlang.regular_expression.python_regex import PythonRegex


class TestPythonRegex:
    """ Tests for python regex """

    # pylint: disable=missing-function-docstring, too-many-public-methods

    def test_with_brackets(self):
        regex = PythonRegex("a[bc]")
        assert regex.accepts(["a", "b"])
        assert regex.accepts(["a", "c"])
        assert not regex.accepts(["a", "b", "c"])
        assert not regex.accepts(["a", "a"])

    def test_range_in_brackets(self):
        regex = PythonRegex("a[a-z]")
        assert regex.accepts(["a", "a"])
        assert regex.accepts(["a", "c"])
        assert regex.accepts(["a", "g"])
        assert regex.accepts(["a", "z"])
        assert not regex.accepts(["a", "b", "c"])
        assert not regex.accepts(["a", "A"])

    def test_range_in_brackets_trap(self):
        regex = PythonRegex("a[a-e-z]")
        assert regex.accepts(["a", "a"])
        assert regex.accepts(["a", "c"])
        assert regex.accepts(["a", "z"])
        assert regex.accepts(["a", "-"])
        assert not regex.accepts(["a", "y"])
        assert not regex.accepts(["a", "f"])

    def test_range_in_brackets_trap2(self):
        regex = PythonRegex("[a-e-g-z]*")
        assert regex.accepts(["a", "-", "y"])

    def test_range_in_brackets_trap2_bis(self):
        regex = PythonRegex(re.compile("[a-e-g-z]*"))
        assert regex.accepts(["a", "-", "y"])

    def test_parenthesis(self):
        regex = PythonRegex("((a)|(b))+")
        assert regex.accepts(["a", "b"])

    def test_plus(self):
        regex = PythonRegex("a+")
        assert not regex.accepts([])
        assert regex.accepts(["a"])
        assert regex.accepts(["a", "a"])

    def test_dot(self):
        regex = PythonRegex("a.")
        assert regex.accepts(["a", "b"])
        assert regex.accepts(["a", "?"])
        assert not regex.accepts(["a", "\n"])
        assert not regex.accepts(["a"])
        assert regex.accepts(["a", "|"])
        assert regex.accepts(["a", "("])
        assert regex.accepts(["a", ")"])
        assert regex.accepts(["a", "."])
        assert regex.accepts(["a", "*"])
        assert regex.accepts(["a", "+"])
        assert regex.accepts(["a", "$"])
        self._test_compare(".", "\n")

    def test_dot_spaces(self):
        regex = PythonRegex("a.")
        assert regex.accepts(["a", " "])
        assert regex.accepts(["a", "\t"])
        assert regex.accepts(["a", "\v"])
        assert regex.accepts(["a", "\r"])

    def test_simple_optional(self):
        regex = PythonRegex("ab?")
        assert regex.accepts(["a"])
        assert regex.accepts(["a", "b"])
        assert not regex.accepts(["a", "a"])

    def test_with_parenthesis_optional(self):
        regex = PythonRegex("a(bb|c)?")
        assert regex.accepts(["a"])
        assert regex.accepts(["a", "b", "b"])
        assert regex.accepts(["a", "c"])
        assert not regex.accepts(["a", "b"])

    def test_escape_question_mark(self):
        regex = PythonRegex(r"ab\?")
        assert regex.accepts(["a", "b", "?"])

    def test_escape_kleene_star(self):
        regex = PythonRegex(r"ab\*")
        assert regex.accepts(["a", "b", "*"])

    def test_escape_plus(self):
        regex = PythonRegex(r"ab\+")
        assert regex.accepts(["a", "b", "+"])
        assert not regex.accepts(["a", "b", "\\"])

    def test_escape_opening_bracket(self):
        regex = PythonRegex(r"a\[")
        assert regex.accepts(["a", "["])

    def test_escape_closing_bracket(self):
        regex = PythonRegex(r"a\]")
        assert regex.accepts(["a", "]"])

    def test_escape_backslash(self):
        regex = PythonRegex(r"a\\")
        assert regex.accepts(["a", "\\"])

    def test_escape_backslash_plus(self):
        regex = PythonRegex(r"a\\+")
        assert regex.accepts(["a", "\\", "\\"])

    def test_escape_backslash_opening_bracket(self):
        regex = PythonRegex(r"a\\[ab]")
        assert regex.accepts(["a", "\\", "a"])
        assert regex.accepts(["a", "\\", "b"])
        self._test_compare(r"a\\[ab]", "a\\a")

    def test_escape_backslash_closing_bracket(self):
        self._test_compare(r"a[ab\\]", "aa")
        self._test_compare(r"a[ab\\]", "ab")
        self._test_compare(r"a[ab\\]", "a\\")

    def test_escape_backslash_question_mark(self):
        regex = PythonRegex(r"a\\?")
        assert regex.accepts(["a"])
        assert regex.accepts(["a", "\\"])
        assert not regex.accepts(["a", "\\", "?"])
        assert not regex.accepts(["a", "\\?"])

    def test_escape_dash_in_brackets(self):
        regex = PythonRegex(r"a[a\-]")
        assert regex.accepts(["a", "a"])
        assert regex.accepts(["a", "-"])

    def test_special_in_brackets_opening_parenthesis(self):
        regex = PythonRegex(r"a[a(]")
        assert regex.accepts(["a", "a"])
        assert regex.accepts(["a", "("])

    def test_special_in_brackets_closing_parenthesis(self):
        regex = PythonRegex(r"a[a)]")
        assert regex.accepts(["a", "a"])
        assert regex.accepts(["a", ")"])

    def test_special_in_brackets_kleene_star(self):
        regex = PythonRegex(r"a[a*]")
        assert regex.accepts(["a", "a"])
        assert regex.accepts(["a", "*"])
        assert not regex.accepts(["a", "a", "a"])

    def test_special_in_brackets_positive_closure(self):
        regex = PythonRegex(r"a[a+]")
        assert regex.accepts(["a", "a"])
        assert regex.accepts(["a", "+"])
        assert not regex.accepts(["a", "a", "a"])

    def test_special_in_brackets_optional(self):
        regex = PythonRegex(r"a[a?]")
        assert regex.accepts(["a", "a"])
        assert regex.accepts(["a", "?"])
        assert not regex.accepts(["a"])

    def test_shortcut_digits(self):
        regex = PythonRegex(r"a\d")
        assert regex.accepts(["a", "0"])
        assert regex.accepts(["a", "1"])

    def test_shortcut_digits_in_brackets(self):
        regex = PythonRegex(r"a[\da]")
        assert regex.accepts(["a", "0"])
        assert regex.accepts(["a", "1"])
        assert regex.accepts(["a", "a"])

    def test_shortcut_spaces(self):
        regex = PythonRegex(r"a\s")
        assert regex.accepts(["a", " "])
        assert regex.accepts(["a", "\t"])

    def test_space(self):
        regex = PythonRegex(" ")
        assert regex.accepts([" "])

    def test_shortcut_word(self):
        regex = PythonRegex(r"a\w")
        assert regex.accepts(["a", "0"])
        assert regex.accepts(["a", "_"])
        assert regex.accepts(["a", "A"])
        assert regex.accepts(["a", "f"])

    def _test_compare(self, regex, s_test):
        r_pyformlang = PythonRegex(regex)
        r_python = re.compile(regex)
        assert (r_python.fullmatch(s_test) is not None) == r_pyformlang.accepts(s_test)

    def test_backslash(self):
        self._test_compare(".*", "\\")
        self._test_compare(".*", "]")

    def test_escape_dot(self):
        self._test_compare("\\.", ".")

    def test_brackets(self):
        self._test_compare(r"[{-}]", "}")
        self._test_compare(r"[{}]", "{")
        self._test_compare(r"[{-}]", "{")
        self._test_compare(r"[{-}]", "-")
        self._test_compare(r"[{-}]", "|")

    def test_brackets_escape(self):
        self._test_compare(r"[\[]", "[")
        self._test_compare(r"[Z-\[]", "Z")
        self._test_compare(r"[Z-\[]", "[")
        self._test_compare(r"[\[-a]", "[")
        self._test_compare(r"[\[-a]", "a")
        self._test_compare(r"[\[-\]]", "[")
        self._test_compare(r"[\[-\]]", "]")
        self._test_compare(r"[Z-\]]", "Z")
        self._test_compare(r"[Z-\]]", "]")
        self._test_compare(r"[\]-a]", "]")
        self._test_compare(r"[\]-a]", "a")

    def test_brackets_end_range_escaped(self):
        self._test_compare(r"[{-\}]", "|")
        self._test_compare(r"[{\}]", "{")
        self._test_compare(r"[{-\}]", "{")
        self._test_compare(r"[{-\}]", "-")
        self._test_compare(r"[{-\}]", "}")

    def test_brackets_backslash_middle(self):
        self._test_compare(r"[a\b]", "b")
        self._test_compare(r"[a\b]", "\b")
        self._test_compare(r"[a\\b]", "a")
        self._test_compare(r"[a\\b]", "b")
        self._test_compare(r"[a\\b]", "\\")
        self._test_compare(r"[a\b]", "a")
        self._test_compare(r"[a\b]", "\\b")
        self._test_compare(r"[a\b]", "\\")

    def test_backslash2(self):
        self._test_compare(r"\t", "t")
        self._test_compare(r"\t", "\t")
        self._test_compare(r"\t", "\\t")
        self._test_compare(r"(a | \t)", "t")
        self._test_compare(r"(a | \t)", "\t")
        self._test_compare(r"(a | \t)", "\\t")

    def test_octal(self):
        self._test_compare(r"\x10", "\x10")
        self._test_compare(r"\110", "\110")
        self._test_compare(r"\\\\x10", "\x10")
        self._test_compare(r"\\\\x10", "\\x10")

    def test_backspace(self):
        self._test_compare(r"a[b\b]", "ab")
        self._test_compare(r"a[b\b]", "a\b")
        self._test_compare(r"\ba[b\b]", "ab")
        self._test_compare(r"\ba[b\b]", "a\b")
        self._test_compare(r"a[b|\b]", "ab")
        self._test_compare(r"a[b|\b]", "a|")

    def test_unicode_name(self):
        self._test_compare(r" ", " ")
        self._test_compare(r"\N{space}", " ")
        self._test_compare(r"\N{space}", "a")

    def test_unicode(self):
        self._test_compare(r"\u1111", "\u1111")
        self._test_compare(r"\U00001111", "\U00001111")

    def test_dot_harder(self):
        self._test_compare(r"\\.", "\\a")
        self._test_compare(r"\\.", "\\.")
        self._test_compare(r"\.", "a")
        self._test_compare(r"\.", ".")
        self._test_compare(r"\\\.", "\\a")
        self._test_compare(r"\\\.", "\\.")

    def test_single_repetition(self):
        self._test_compare(r"\d{3}-\d{3}-\d{4}", "012-876-3789")
        self._test_compare(r"a{5}b", "ab")
        self._test_compare(r"a{5}b", "aaaaab")
        self._test_compare(r"a{5b", "aaaaab")
        self._test_compare(r"a{5b", "a{5b")
        self._test_compare(r"T{4}P{3}", "TTTTTTPPPPPPPPPPPP")

    def test_range_repetition(self):
        self._test_compare(r"a{2,5}b", "ab")
        self._test_compare(r"a{2,5}b", "aab")
        self._test_compare(r"a{2,5}b", "aaaaab")
        self._test_compare(r"a{2,5}b", "aaaaaab")
        self._test_compare(r"a{2,5,7}b", "aaaaab")
        self._test_compare(r"a{2,5,7}b", "a{2,5,7}b")
        self._test_compare(r"ab{2,5}", "ab")
        self._test_compare(r"ab{2,5}", "abbb")
        self._test_compare(r"ab{2,5}", "abbbbb")
        self._test_compare(r"ab{2,5}", "abbbbbbbbb")
        self._test_compare(r"[a-z]{1,3}", "")
        self._test_compare(r"[a-z]{1,3}", "d")
        self._test_compare(r"[a-z]{1,3}", "do")
        self._test_compare(r"[a-z]{1,3}", "dpo")
        self._test_compare(r"[a-z]{1,3}", "dpoz")

    def test_repetition_zero_minimum(self):
        self._test_compare(r"a{0,2}", "")
        self._test_compare(r"a{0,2}", "aa")
        self._test_compare(r"a{0,2}", "aaa")
        self._test_compare(r"(ab){0,1}", "")
        self._test_compare(r"(ab){0,1}", "ab")
        self._test_compare(r"(ab){0,1}", "abab")
        self._test_compare(r"\d{0,3}", "")
        self._test_compare(r"\d{0,3}", "1234")
        self._test_compare(r"a{0}", "")
        self._test_compare(r"a{0}", "a")
        self._test_compare(r"a{0,0}", "")
        self._test_compare(r"a{0,0}", "a")
        self._test_compare(r"xa{0}y", "xy")
        self._test_compare(r"xa{0}y", "xay")

    def test_error_backslash(self):
        self._test_compare(r"[a\\\\\\]]", "\\]")
        self._test_compare(r"\"([d\"\\\\]|\\\\.)*\"", '"d\\"')
        self._test_compare(r"[a\\\\]", "a")
        self._test_compare(r"\"([^\"\\\\]|\\\\.)*\"", '"ddd"')
        self._test_compare(r"([a-z_]+:\s([^,\n]+,)*[^,\n]*)", "abho-ja: njzk,szi,szkok")

    def test_negation_brackets(self):
        self._test_compare(r"[^abc]*", "")
        self._test_compare(r"[^abc]*", "a")
        self._test_compare(r"[^abc]*", "b")
        self._test_compare(r"[^abc]*", "c")
        self._test_compare(r"[^abc]*", "d")
        self._test_compare(r"[^abc]*", "dga")
        self._test_compare(r"[^abc]*", "dgh")
        self._test_compare(r"[^?]*", "dgh")

    def test_question_mark(self):
        self._test_compare(r".", "?")
        self._test_compare(r"a(a|b)?", "a")
        self._test_compare(r"a(a|b)\?", "ab?")

    def _test_compare_all(self, regex, words):
        for word in words:
            self._test_compare(regex, word)

    def test_empty_alternatives_and_groups(self):
        words = ["", "a", "b", "ab", "aa"]
        for regex in ["", "a|", "|a", "a||b", "(a|)b", "()", "a()", "(|)",
                      "(()|a)*", "a(|b)"]:
            self._test_compare_all(regex, words)

    def test_negated_sets(self):
        self._test_compare_all(r"[^a]", ["^", "\n", "a", "b"])
        self._test_compare_all(r"[^.]", [".", "a"])
        self._test_compare_all(r"[^$]", ["$", "a"])
        self._test_compare_all(r"[^\t]", ["\t", "t"])
        self._test_compare_all(r"[^\d]", ["1", "a"])
        self._test_compare_all(r"[^\[]", ["[", "a"])
        self._test_compare_all(r"[^-a]", ["-", "a", "_", "^"])
        self._test_compare_all(r"[^]a]", ["]", "a", "b"])

    def test_special_characters_in_sets(self):
        self._test_compare_all(r"[.]", [".", "a", ""])
        self._test_compare_all(r"[$]", ["$", ""])
        self._test_compare_all(r"[$-.]", ["", "$", "-", "a"])
        self._test_compare_all(r"[\d*]", ["*", "1", "a"])
        self._test_compare_all(r"[\w+]", ["+", "a", "-"])
        self._test_compare_all(r"[\d(]", ["(", "1"])
        self._test_compare_all(r"[]a]", ["]", "a", "b"])
        # Python warns that "[[" may become a nested set in the future.
        with pytest.warns(FutureWarning):
            self._test_compare_all(r"[[a]", ["[", "a", "b"])

    def test_negated_shortcuts(self):
        words = ["a", "D", "1", "-", " ", "_", "\t"]
        for regex in [r"\D", r"\W", r"\S", r"[\Da]", r"[^\D]", r"\W+"]:
            self._test_compare_all(regex, words)

    def test_open_repetitions(self):
        words = ["", "a", "aa", "aaa", "a{2,}", "a{,2}", "a{,}"]
        for regex in ["a{2,}", "a{,2}", "a{,}", "a{0,}", "(ab){1,}"]:
            self._test_compare_all(regex, words + ["ab", "abab"])

    def test_escape_sequences(self):
        backslash = "\\"
        self._test_compare_all(r"\x4a", ["J", "x4a"])
        self._test_compare_all(r"\v", ["\v", "v"])
        self._test_compare_all(r"\a", ["\a", "a"])
        self._test_compare_all(r"\0", ["\0", "0"])
        self._test_compare_all(r"\01", ["\x01", "01"])
        self._test_compare_all(r"a\x0Ab", ["a\nb", "ab"])
        self._test_compare_all(r"[\x41]", ["A", "x"])
        self._test_compare_all(r"[\t-\r]", ["\n", "\v", "t"])
        self._test_compare_all(r"\x41{2}", ["AA", "A11"])
        self._test_compare_all(r"\x41+", ["AA", "A"])
        self._test_compare_all(r"\x41?", ["", "A"])
        self._test_compare_all(r"\ ", [" ", "\\"])
        self._test_compare_all(r"\\d", ["\\d", "1"])
        self._test_compare_all(r"\N{DIGIT ONE}", ["1"])
        self._test_compare_all("[" + backslash + "u0041]", ["A"])
        self._test_compare_all(r"\x08a", ["\x08a", "a"])

    def test_unsupported_features(self):
        for regex in [r"(a)\1", "(?P<x>a)(?P=x)", "a*+", "a++", "a{1,2}+",
                      "(?=a)a", "(?!b)a", "(?<=a)b", "(?<!a)b", r"a\b",
                      r"\Ba", "(?i)a", "(?i:a)", "(?>a)", "a^b", "a$b",
                      r"a\Ab", "(^a)*"]:
            # Before Python 3.11, re itself rejects possessive quantifiers
            with pytest.raises((MisformedRegexError, re.error)):
                PythonRegex(regex)
        with pytest.raises(MisformedRegexError):
            PythonRegex(re.compile("a", re.IGNORECASE))

    def test_anchors_and_lazy_quantifiers(self):
        words = ["", "a", "aa", "ab", "b", "abab"]
        for regex in ["^a", r"\Aa", "a$", r"a\Z", "^a|b$", "(^a|b)a",
                      "a*?", "a+?", "a??", "a{2}?", "(ab){1,2}?",
                      "(?:ab)+", "(?P<x>a|b)b"]:
            self._test_compare_all(regex, words)

    def test_long_python_regex(self):
        self._test_compare("a" * 80 + ".", "a" * 81)
        self._test_compare("a{200}", "a" * 200)
