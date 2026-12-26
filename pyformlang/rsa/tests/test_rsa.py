""" Tests for RSA """
import pydot

from pyformlang.finite_automaton import EpsilonNFA
from pyformlang.finite_automaton.symbol import Symbol
from pyformlang.regular_expression import Regex

from pyformlang.rsa.recursive_automaton import RecursiveAutomaton
from pyformlang.rsa.box import Box


class TestRSA:
    """ Test class for RSA """
    def test_creation(self):
        """ Test the creation of an RSA """
        # S -> a S b | a b
        regex = Regex("a S b | a b")
        enfa = regex.to_epsilon_nfa()
        dfa = enfa.minimize()
        box = Box(dfa, "S")
        rsa_1 = RecursiveAutomaton(box, set())

        assert rsa_1.get_number_boxes() == 1
        assert box == rsa_1.get_box_by_nonterminal("S")
        assert rsa_1.nonterminals == {Symbol("S")}
        assert rsa_1.start_nonterminal == Symbol("S")

        rsa_2 = RecursiveAutomaton.from_regex(regex, "S")

        assert rsa_2 == rsa_1

    def test_from_regex(self):
        """ Test creation of an RSA from a regex"""
        # S -> a*
        rsa_2 = RecursiveAutomaton.from_regex(Regex("a*"), "S")

        enfa = Regex("a*").to_epsilon_nfa()
        dfa = enfa.minimize()
        box = Box(dfa, "S")
        rsa_1 = RecursiveAutomaton(box, set())

        assert rsa_2 == rsa_1

    def test_is_equals_to(self):
        """ Test the equals of two RSAs"""
        # S -> a* b*
        rsa_1 = RecursiveAutomaton.from_regex(Regex("a* b*"), "S")

        # S -> a+ b+
        rsa_2 = RecursiveAutomaton.from_regex(Regex("a a* b b*"), "S")

        assert rsa_1 != rsa_2

    def test_from_ebnf(self):
        """ Test reading RSA from ebnf"""
        # g1: S -> a S b | a b
        rsa1_g1 = RecursiveAutomaton.from_ebnf("S -> a S b | a b")
        rsa2_g1 = RecursiveAutomaton.from_regex(
            Regex("a S b | a b"), "S")

        assert rsa1_g1 == rsa2_g1

        # g2: S -> a V b
        #     V -> c S d | c d
        rsa1_g2 = RecursiveAutomaton.from_ebnf("""
            S -> a V b
            V -> c S d | c d""")
        assert rsa1_g2.get_number_boxes() == 2
        assert rsa1_g2.nonterminals == {Symbol("S"), Symbol("V")}

        dfa_s = Regex("a V b").to_epsilon_nfa().minimize()
        assert rsa1_g2.get_box_by_nonterminal("S") == Box(dfa_s, "S")

        dfa_v = Regex("c S d | c d").to_epsilon_nfa().minimize()
        assert rsa1_g2.get_box_by_nonterminal("V") == Box(dfa_v, "V")

    def test_from_ebnf_empty_alternative(self):
        """ An empty alternative is the empty word """
        rsa_empty = RecursiveAutomaton.from_ebnf("S -> a S b |")
        rsa_epsilon = RecursiveAutomaton.from_ebnf("S -> a S b | epsilon")
        assert rsa_empty == rsa_epsilon
        dfa = Regex("a S b | $").to_epsilon_nfa().minimize()
        assert rsa_empty.get_box_by_nonterminal("S") == Box(dfa, "S")
        rsa_nested = RecursiveAutomaton.from_ebnf("S -> (a | ) b")
        dfa = Regex("(a | $) b").to_epsilon_nfa().minimize()
        assert rsa_nested.get_box_by_nonterminal("S") == Box(dfa, "S")

    def test_to_dot_non_string_states(self):
        """ Boxes with states which are not strings """
        box = Box(Regex("a b").to_epsilon_nfa(), "S")
        dot = RecursiveAutomaton(box, set()).to_dot()
        assert '[label = "a"]' in dot
        assert '[label = "b"]' in dot

    def test_to_dot_quotes_in_states(self):
        """ States containing quotes """
        enfa = EpsilonNFA()
        enfa.add_start_state('q"0')
        enfa.add_final_state("q'1")
        enfa.add_transition('q"0', "a", "q'1")
        boxes = _get_dot_boxes(RecursiveAutomaton(Box(enfa, "S"), set()))
        assert boxes == {'"S"': {('"q\\"0"', '"a"', '"q\'1"')}}

    def test_to_dot_distinct_nodes(self):
        """ Two boxes do not share their nodes """
        rsa = RecursiveAutomaton.from_ebnf("S -> a V\nV -> b")
        graph, = pydot.graph_from_dot_data(rsa.to_dot())
        nodes = {}
        for subgraph in graph.get_subgraphs():
            name = subgraph.get("label")
            nodes[name] = _get_nodes(subgraph)
            for edge in subgraph.get_edges():
                assert edge.get_source() in nodes[name]
                assert edge.get_destination() in nodes[name]
        assert len(nodes['"S"']) == 3
        assert len(nodes['"V"']) == 2
        assert not nodes['"S"'] & nodes['"V"']

    def test_to_dot_quote_in_nonterminal(self):
        """ E and E' are two different boxes """
        rsa = RecursiveAutomaton.from_ebnf(
            "E -> T E'\nE' -> p T E' | $\nT -> n", "E")
        graph, = pydot.graph_from_dot_data(rsa.to_dot())
        subgraphs = {subgraph.get("label"): subgraph
                     for subgraph in graph.get_subgraphs()}
        assert set(subgraphs) == {'"E"', '"E\'"', '"T"'}
        assert not _get_nodes(subgraphs['"E"']) & \
            _get_nodes(subgraphs['"E\'"'])
        labels = {edge.get_label()
                  for edge in subgraphs['"E"'].get_edges()}
        assert labels == {'"T"', '"E\'"'}

    def test_to_dot_special_characters(self):
        """ The dot text is valid for all the nonterminals and labels """
        for name in ["Expr-List", "<S>", "A B", "A.B", 'A"', "A\\"]:
            enfa = EpsilonNFA()
            enfa.add_start_state(0)
            enfa.add_final_state(1)
            enfa.add_transition(0, name, 1)
            rsa = RecursiveAutomaton(Box(enfa, name), set())
            escaped = name.replace("\\", "\\\\").replace('"', '\\"')
            escaped = f'"{escaped}"'
            assert _get_dot_boxes(rsa) == {escaped: {('"0"', escaped, '"1"')}}

    def test_to_dot_underscores_in_names(self):
        """ Nonterminals and states with underscores do not share nodes """
        boxes = []
        for nonterminal, state in [("A", "B_1"), ("A_B", "1")]:
            enfa = EpsilonNFA()
            enfa.add_start_state(state)
            enfa.add_final_state("q")
            enfa.add_transition(state, "x", "q")
            boxes.append(Box(enfa, nonterminal))
        rsa = RecursiveAutomaton(boxes[0], set(boxes))
        assert _get_dot_boxes(rsa) == {
            '"A"': {('"B_1"', '"x"', '"q"')},
            '"A_B"': {('"1"', '"x"', '"q"')}}
        graph, = pydot.graph_from_dot_data(rsa.to_dot())
        subgraph_a, subgraph_ab = graph.get_subgraphs()
        assert not _get_nodes(subgraph_a) & _get_nodes(subgraph_ab)

    def test_to_dot_same_text_names(self):
        """ Names which are different but written the same are not merged """
        enfa = EpsilonNFA()
        enfa.add_start_state(1)
        enfa.add_final_state("1")
        enfa.add_transition(1, "a", "1")
        box_int = Box(enfa, Symbol(1))
        box_str = Box(enfa, Symbol("1"))
        rsa = RecursiveAutomaton(box_int, {box_int, box_str})
        graph, = pydot.graph_from_dot_data(rsa.to_dot())
        subgraphs = graph.get_subgraphs()
        assert len(subgraphs) == 2
        for subgraph in subgraphs:
            assert len(_get_nodes(subgraph)) == 2
            edge, = subgraph.get_edges()
            assert edge.get_source() != edge.get_destination()
        assert not _get_nodes(subgraphs[0]) & _get_nodes(subgraphs[1])


def _get_dot_boxes(rsa):
    """ Parses the dot text of a RSA and gives, for the label of each box, \
the labels of its transitions """
    graph, = pydot.graph_from_dot_data(rsa.to_dot())
    boxes = {}
    for subgraph in graph.get_subgraphs():
        labels = {node.get_name(): node.get("label")
                  for node in subgraph.get_nodes()
                  if node.get_name() not in ("node", "edge")}
        boxes[subgraph.get("label")] = {
            (labels[edge.get_source()], edge.get_label(),
             labels[edge.get_destination()])
            for edge in subgraph.get_edges()}
    return boxes


def _get_nodes(subgraph):
    """ Gives the states, without the default attributes (node and edge) """
    return {node.get_name() for node in subgraph.get_nodes()
            if node.get_name() not in ("node", "edge")}
