"""
Representation of a box for recursive automaton
"""
from typing import Union

from pyformlang.finite_automaton.epsilon_nfa import EpsilonNFA
from pyformlang.finite_automaton.finite_automaton import to_symbol
from pyformlang.finite_automaton.symbol import Symbol


class Box:
    """ Represents a box for recursive automaton

    This class represents a box for recursive automaton

    Parameters
    ----------
    enfa : :class:`~pyformlang.finite_automaton.EpsilonNFA`
        A epsilon nfa
    nonterminal : :class:`~pyformlang.finite_automaton.Symbol`
        A nonterminal for epsilon nfa

    """

    def __init__(self, enfa: EpsilonNFA, nonterminal: Union[Symbol, str]):
        self._dfa = enfa

        nonterminal = to_symbol(nonterminal)
        self._nonterminal = nonterminal

    def to_subgraph_dot(self):
        """Creates a named subgraph representing a box"""
        graph = self._dfa.to_networkx()
        strange_nodes = []
        nonterminal = _to_dot_text(self.nonterminal.value).replace(".", "")
        dot_string = (f'subgraph cluster_{nonterminal}\n'
                      f'{{ label="{nonterminal}"\n'
                      f'fontname="Helvetica,Arial,sans-serif"\n'
                      f'node [fontname="Helvetica,Arial,sans-serif"]\n'
                      f'edge [fontname="Helvetica,Arial,sans-serif"]\n'
                      f'rankdir=LR;\n'
                      f'node [shape = circle style=filled fillcolor=white]')
        for node, data in graph.nodes(data=True):
            if 'is_start' not in data.keys() or 'is_final' not in data.keys():
                strange_nodes.append(node)
                continue
            # The nodes of all the boxes live in the same graph, so they are
            # prefixed by the nonterminal of their box
            node_id = f'{nonterminal}_{_to_dot_text(node)}'
            attributes = f'label = "{_to_dot_text(node)}"'
            if data['is_start']:
                attributes += ' fillcolor = green'
            if data['is_final']:
                attributes += ' shape = doublecircle'
            dot_string += f'\n"{node_id}" [{attributes}];'
        graph.remove_nodes_from(strange_nodes)
        for node_from, node_to, data in graph.edges(data=True):
            node_from = f'{nonterminal}_{_to_dot_text(node_from)}'
            node_to = f'{nonterminal}_{_to_dot_text(node_to)}'
            label = _to_dot_text(data['label'])
            dot_string += (f'\n"{node_from}" -> "{node_to}" '
                           f'[label = "{label}"];')
        dot_string += "\n}"
        return dot_string

    @property
    def dfa(self):
        """ Box's dfa """
        return self._dfa

    @property
    def nonterminal(self):
        """ Box's nonterminal """
        return self._nonterminal

    @property
    def start_states(self):
        """ The start states """
        return self._dfa.start_states

    @property
    def final_states(self):
        """ The final states """
        return self._dfa.final_states

    def is_equivalent_to(self, other):
        """ Check whether two boxes are equivalent

        Parameters
        ----------
        other : :class:`~pyformlang.rsa.Box`
            A sequence of input symbols

        Returns
        ----------
        are_equivalent : bool
            Whether the two boxes are equivalent or not
        """

        if not isinstance(other, Box):
            return False

        return self._dfa.is_equivalent_to(other.dfa) and self.nonterminal == other.nonterminal

    def __eq__(self, other):
        return self.is_equivalent_to(other)

    def __hash__(self):
        return self._nonterminal.__hash__()


def _to_dot_text(text):
    """ Turns a node or a label into a text which can be quoted in dot """
    return str(text).replace('"', '').replace("'", "")
