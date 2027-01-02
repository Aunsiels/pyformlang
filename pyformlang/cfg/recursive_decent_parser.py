"""
A recursive decent parser.
"""

from pyformlang.cfg import Variable, Epsilon
from pyformlang.cfg.cfg import NotParsableException
from pyformlang.cfg.parse_tree import ParseTree
from pyformlang.cfg.utils import to_terminal


def _get_index_to_extend(current_expansion, left):
    order = enumerate(current_expansion)
    if not left:
        order = reversed(list(order))
    for i, symbol in order:
        if isinstance(symbol[0], Variable):
            return i, symbol
    return -1, None


class RecursiveDecentParser:
    """
        A recursive Top-Down parser

        Parameters
        ----------
        cfg : :class:`~pyformlang.cfg.CFG`
            A context-free Grammar

    """

    def __init__(self, cfg):
        self._cfg = cfg

    def get_parse_tree(self, word, left=True):
        """
            Get a parse tree for a given word

            Parameters
            ----------
            word : list
                The word to parse
            left
                If we do the recursive from the left or the right(left by \
                default)

            Returns
            -------
            parse_tree : :class:`~pyformlang.cfg.ParseTree`
                The parse tree

            Raises
            --------
            NotParsableException
                When the word cannot be parsed

        """
        word = [to_terminal(x) for x in word if x != Epsilon()]
        parse_tree = ParseTree(self._cfg.start_symbol)
        starting_expansion = [(self._cfg.start_symbol, parse_tree)]
        if self._get_parse_tree_sub(word, starting_expansion, left):
            return parse_tree
        raise NotParsableException

    @staticmethod
    def _match(word, current_expansion):
        """ Check if the expansion can fit the word when each variable \
        stands for any number of terminals """
        # The blocks of terminals before, between and after the variables
        blocks = [[]]
        for symbol, _ in current_expansion:
            if isinstance(symbol, Variable):
                blocks.append([])
            else:
                blocks[-1].append(symbol)
        first, last = blocks[0], blocks[-1]
        if len(blocks) == 1:
            return word == first
        start = len(first)
        end = len(word) - len(last)
        if start > end or word[:start] != first or word[end:] != last:
            return False
        # Taking the leftmost place for each block leaves the most room for
        # the next ones, so there is no need to backtrack
        for block in blocks[1:-1]:
            while start + len(block) <= end and \
                    word[start:start + len(block)] != block:
                start += 1
            start += len(block)
            if start > end:
                return False
        return True

    def _get_parse_tree_sub(self, word, current_expansion, left=True):
        if not self._match(word, current_expansion):
            return False
        extend_idx, to_expand = _get_index_to_extend(current_expansion, left)
        # Nothing else to extend, we are done
        if to_expand is None:
            return True
        begin = current_expansion[:extend_idx]
        end = current_expansion[extend_idx + 1:]
        for production in self._cfg.productions:
            if production.head == to_expand[0]:
                replacement = [(x, ParseTree(x)) for x in production.body]
                new_expansion = begin + replacement + end
                if self._get_parse_tree_sub(word, new_expansion, left):
                    to_expand[1].sons = [x[1] for x in replacement]
                    return True
        return False

    def is_parsable(self, word, left=True):
        """
        Whether a word is parsable or not

        Parameters
        ----------
        word : list
                The word to parse
        left
            If we do the recursive from the left or the right(left by \
            default)

        Returns
        -------
        is_parsable : bool
            If the word is parsable

        Raises
        --------
        NotParsableException
            When the word cannot be parsed
        RecursionError
            If the recursion goes too deep. This error occurs because some \
            the algorithm is not guaranteed to terminate with left/right \
            recursive grammars.

        """
        try:
            self.get_parse_tree(word, left)
        except NotParsableException:
            return False
        return True
