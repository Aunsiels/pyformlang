"""
A class to read Python format regex
"""

import re
import string
import unicodedata

# pylint: disable=cyclic-import
from pyformlang.regular_expression import regex, MisformedRegexError
from pyformlang.regular_expression.regex_objects import escape_symbol

# The characters matched by "." and by the negations ([^...], \D, \S, \W)
PRINTABLES = set(string.printable)

DIGITS = set(string.digits)
WHITESPACES = set(" \t\n\r\f\v")
WORD_CHARACTERS = set(string.ascii_letters + string.digits + "_")

SHORTCUTS = {
    "d": DIGITS,
    "D": PRINTABLES - DIGITS,
    "s": WHITESPACES,
    "S": PRINTABLES - WHITESPACES,
    "w": WORD_CHARACTERS,
    "W": PRINTABLES - WORD_CHARACTERS,
}

CONTROL_CHARACTERS = {
    "a": "\a",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "v": "\v",
}

# Number of hexadecimal digits after \x, \u and \U
HEXADECIMAL_ESCAPES = {"x": 2, "u": 4, "U": 8}

OCTAL_DIGITS = set("01234567")
DECIMAL_DIGITS = set("0123456789")

# Only ASCII digits, as in the re module
REPETITION = re.compile(r"\{([0-9]*)(,([0-9]*))?\}")


class PythonRegex(regex.Regex):
    """ Represents a regular expression as used in Python.

    It adds the following features to the basic regex:

    * Set of characters with []
    * Inverse set of character with [^...]
    * positive closure +
    * . for all printable characters
    * ? for optional character/group
    * Repetition of characters with {m}, {m,n}, {m,} and {,n}
    * Shortcuts: \\d, \\s, \\w, \\D, \\S, \\W
    * Escaped characters, such as \\t, \\x41 or \\N{DIGIT ONE}
    * Non-capturing groups (?:...) and named groups (?P<name>...)
    * Lazy quantifiers, which describe the same language as greedy ones

    As the whole string is matched, a leading ^ or \\A, a trailing $ or \\Z
    and a leading \\b are ignored. Features beyond regular languages or
    changing the meaning of the regex raise a MisformedRegexError:
    backreferences, lookarounds, other anchors and word boundaries,
    possessive quantifiers, atomic groups, conditional groups and flags.

    Parameters
    ----------
    python_regex : Union[str, Pattern[str]]
        The regex represented as a string or a compiled regex (
        re.compile(...))

    Raises
    ------
    MisformedRegexError
        If the regular expression is misformed or not supported.

    Examples
    --------
    Python regular expressions wrapper

    >>> from pyformlang.regular_expression import PythonRegex

    >>> p_regex = PythonRegex("a+[cd]")
    >>> p_regex.accepts(["a", "a", "d"])
    True

    As the alphabet is composed of single characters, one could also write

    >>> p_regex.accepts("aad")
    True
    >>> p_regex.accepts(["d"])
    False

    """

    def __init__(self, python_regex):
        if isinstance(python_regex, str):
            compiled = re.compile(python_regex)  # Check if it is valid
        else:
            compiled = python_regex
            python_regex = python_regex.pattern
        if compiled.flags & ~re.UNICODE:
            raise MisformedRegexError("Flags are not supported.",
                                      python_regex)
        self._python_regex = python_regex
        super().__init__(_PythonRegexTranslator(python_regex).translate())


class _Fragment:
    """ A part of a Python regex translated into the syntax of Regex

    Parameters
    ----------
    text : str
        The translation, empty when the part only matches the empty word
    start_anchored : bool
        Whether the part contains ^ or \\A
    end_anchored : bool
        Whether the part contains $ or \\Z
    """

    # pylint: disable=too-few-public-methods

    def __init__(self, text, start_anchored=False, end_anchored=False):
        self.text = text
        self.start_anchored = start_anchored
        self.end_anchored = end_anchored


class _PythonRegexTranslator:
    """ Translates a valid Python regex into the syntax of Regex

    It follows the rules of the parser of the re module.

    Parameters
    ----------
    python_regex : str
        The Python regex, already checked by re.compile
    """

    def __init__(self, python_regex):
        self._regex = python_regex
        self._position = 0

    def translate(self):
        """ Gives the translation into the syntax of Regex """
        # A word boundary at the beginning is ignored
        while self._regex.startswith("\\b", self._position):
            self._position += 2
        return self._parse_alternation().text or "$"

    def _error(self, message):
        return MisformedRegexError(message, self._regex)

    def _peek(self, offset=0):
        position = self._position + offset
        return self._regex[position:position + 1]

    def _parse_alternation(self):
        branches = [self._parse_branch()]
        while self._peek() == "|":
            self._position += 1
            branches.append(self._parse_branch())
        if len(branches) == 1:
            return branches[0]
        text = " | ".join(branch.text or "$" for branch in branches)
        return _Fragment(text,
                         any(branch.start_anchored for branch in branches),
                         any(branch.end_anchored for branch in branches))

    def _parse_branch(self):
        texts = []
        start_anchored = False
        end_anchored = False
        while self._peek() not in ("", "|", ")"):
            item = self._parse_quantified_item()
            # Anchors are only allowed where they do nothing
            if item.start_anchored and texts:
                raise self._error("^ and \\A must be at the beginning.")
            if end_anchored and item.text:
                raise self._error("$ and \\Z must be at the end.")
            start_anchored = start_anchored or item.start_anchored
            end_anchored = end_anchored or item.end_anchored
            if item.text:
                texts.append(item.text)
        return _Fragment(" ".join(texts), start_anchored, end_anchored)

    def _parse_quantified_item(self):
        item = self._parse_item()
        bounds = self._parse_quantifier()
        if bounds is None:
            return item
        if item.start_anchored or item.end_anchored:
            raise self._error("Repeated anchors are not supported.")
        return _Fragment(_repeat(item.text, *bounds))

    def _parse_quantifier(self):
        """ Gives the minimum and the maximum (None when unbounded) """
        character = self._peek()
        if character in ("*", "+", "?"):
            self._position += 1
            bounds = {"*": (0, None), "+": (1, None), "?": (0, 1)}[character]
        else:
            match = REPETITION.match(self._regex, self._position)
            # {} is not a repetition, but the characters { and }
            if match is None or match.group(0) == "{}":
                return None
            self._position = match.end()
            minimum = int(match.group(1) or "0")
            if match.group(2) is None:
                bounds = (minimum, minimum)
            elif match.group(3):
                bounds = (minimum, int(match.group(3)))
            else:
                bounds = (minimum, None)
        if self._peek() == "?":
            # A lazy quantifier matches the same words as a greedy one
            self._position += 1
        elif self._peek() == "+":
            raise self._error("Possessive quantifiers are not supported.")
        return bounds

    def _parse_item(self):
        character = self._peek()
        if character == "(":
            return self._parse_group()
        if character == "[":
            return _Fragment(_union(self._parse_set()))
        if character == "\\":
            return self._parse_escape()
        self._position += 1
        if character == ".":
            return _Fragment(_union(PRINTABLES - {"\n"}))
        if character == "^":
            return _Fragment("", start_anchored=True)
        if character == "$":
            return _Fragment("", end_anchored=True)
        return _Fragment(escape_symbol(character))

    def _parse_group(self):
        self._position += 1
        if self._regex.startswith("?:", self._position):
            self._position += 2
        elif self._regex.startswith("?P<", self._position):
            self._position = self._regex.index(">", self._position) + 1
        elif self._peek() == "?":
            raise self._error("Lookarounds, backreferences, atomic groups, "
                              "flags and comments are not supported.")
        inner = self._parse_alternation()
        self._position += 1
        text = "(" + inner.text + ")" if inner.text else ""
        return _Fragment(text, inner.start_anchored, inner.end_anchored)

    def _parse_escape(self):
        character = self._peek(1)
        if character in SHORTCUTS:
            self._position += 2
            return _Fragment(_union(SHORTCUTS[character]))
        if character == "A":
            self._position += 2
            return _Fragment("", start_anchored=True)
        if character == "Z":
            self._position += 2
            return _Fragment("", end_anchored=True)
        if character in ("b", "B"):
            raise self._error("Word boundaries are not supported.")
        if character in DECIMAL_DIGITS and not self._is_octal_escape():
            raise self._error("Backreferences are not supported.")
        return _Fragment(escape_symbol(self._parse_character_escape()))

    def _is_octal_escape(self):
        """ Whether the escape starting with a digit is an octal escape """
        return self._peek(1) == "0" or (
            self._peek(1) in OCTAL_DIGITS and self._peek(2) in OCTAL_DIGITS
            and self._peek(3) in OCTAL_DIGITS)

    def _parse_character_escape(self):
        """ Reads an escape representing a single character """
        character = self._peek(1)
        self._position += 2
        if character in CONTROL_CHARACTERS:
            return CONTROL_CHARACTERS[character]
        if character in HEXADECIMAL_ESCAPES:
            end = self._position + HEXADECIMAL_ESCAPES[character]
            code = self._regex[self._position:end]
            self._position = end
            return chr(int(code, 16))
        if character == "N":
            end = self._regex.index("}", self._position)
            name = self._regex[self._position + 1:end]
            self._position = end + 1
            return unicodedata.lookup(name)
        if character in OCTAL_DIGITS:
            # Up to three octal digits
            code = character
            while len(code) < 3 and self._peek() in OCTAL_DIGITS:
                code += self._peek()
                self._position += 1
            return chr(int(code, 8))
        return character

    def _parse_set(self):
        """ Reads [...] and gives the set of the matched characters """
        self._position += 1
        negated = self._peek() == "^"
        if negated:
            self._position += 1
        characters = set()
        # A ] at the beginning is a character
        first = True
        while self._peek() != "]" or first:
            first = False
            low = self._parse_set_item()
            if isinstance(low, set):
                characters |= low
            elif self._peek() == "-" and self._peek(1) != "]":
                self._position += 1
                high = self._parse_set_item()
                characters |= {chr(code)
                               for code in range(ord(low), ord(high) + 1)}
            else:
                characters.add(low)
        self._position += 1
        if negated:
            return PRINTABLES - characters
        return characters

    def _parse_set_item(self):
        """ Gives a character, or a set of characters for shortcuts """
        character = self._peek()
        if character != "\\":
            self._position += 1
            return character
        if self._peek(1) in SHORTCUTS:
            self._position += 2
            return SHORTCUTS[self._peek(-1)]
        if self._peek(1) == "b":
            # In a set, \b is the backspace
            self._position += 2
            return "\b"
        return self._parse_character_escape()


def _union(characters):
    """ Translates a set of characters """
    if not characters:
        # Empty parentheses are the empty language
        return "()"
    return "(" + " | ".join(escape_symbol(character)
                            for character in sorted(characters)) + ")"


def _repeat(text, minimum, maximum):
    """ Translates a repetition, maximum being None when unbounded """
    if not text or maximum == 0:
        return ""
    parts = [text] * minimum
    if maximum is None:
        parts.append(text + " *")
    else:
        parts += ["(" + text + " | $)"] * (maximum - minimum)
    return " ".join(parts)
