""" Finite State Transducer """
import json
from typing import Any, Iterable

import networkx as nx
from networkx.drawing.nx_pydot import write_dot

from pyformlang.indexed_grammar import DuplicationRule, ProductionRule, \
    EndRule, ConsumptionRule, IndexedGrammar, Rules


class FST:
    """ Representation of a Finite State Transducer"""

    def __init__(self):
        self._states = set()  # Set of states
        self._input_symbols = set()  # Set of input symbols
        self._output_symbols = set()  # Set of output symbols
        # Dict from _states x _input_symbols U {epsilon} into a subset of
        # _states X _output_symbols*
        self._delta = {}
        self._start_states = set()
        self._final_states = set()  # _final_states is final states

    @property
    def states(self):
        """ Get the states of the FST

        Returns
        ----------
        states : set of any
            The states
        """
        return self._states

    @property
    def input_symbols(self):
        """ Get the input symbols of the FST

        Returns
        ----------
        input_symbols : set of any
            The input symbols of the FST
        """
        return self._input_symbols

    @property
    def output_symbols(self):
        """ Get the output symbols of the FST

        Returns
        ----------
        output_symbols : set of any
            The output symbols of the FST
        """
        return self._output_symbols

    @property
    def start_states(self):
        """ Get the start states of the FST

        Returns
        ----------
        start_states : set of any
            The start states of the FST
        """
        return self._start_states

    @property
    def final_states(self):
        """ Get the final states of the FST

        Returns
        ----------
        final_states : set of any
            The final states of the FST
        """
        return self._final_states

    @property
    def transitions(self):
        """Gives the transitions as a dictionary"""
        return self._delta

    def get_number_transitions(self) -> int:
        """ Get the number of transitions in the FST

        Returns
        ----------
        n_transitions : int
            The number of transitions
        """
        return sum(len(x) for x in self._delta.values())

    def add_transition(self, s_from: Any,
                       input_symbol: Any,
                       s_to: Any,
                       output_symbols: Iterable[Any]):
        """ Add a transition to the FST

        Parameters
        -----------
        s_from : any
            The source state
        input_symbol : any
            The symbol to read
        s_to : any
            The destination state
        output_symbols : iterable of Any
            The symbols to output
        """
        output_symbols = list(output_symbols)
        self._states.add(s_from)
        self._states.add(s_to)
        if input_symbol != "epsilon":
            self._input_symbols.add(input_symbol)
        for output_symbol in output_symbols:
            if output_symbol != "epsilon":
                self._output_symbols.add(output_symbol)
        head = (s_from, input_symbol)
        if head in self._delta:
            self._delta[head].append((s_to, output_symbols))
        else:
            self._delta[head] = [(s_to, output_symbols)]

    def add_transitions(self, transitions_list):
        """
        Adds several transitions to the FST

        Parameters
        ----------
        transitions_list : list of tuples
            The tuples have the form (s_from, in_symbol, s_to, out_symbols)
        """
        for s_from, input_symbol, s_to, output_symbols in transitions_list:
            self.add_transition(
                s_from,
                input_symbol,
                s_to,
                output_symbols
            )

    def add_start_state(self, start_state: Any):
        """ Add a start state

        Parameters
        ----------
        start_state : any
            The start state
        """
        self._states.add(start_state)
        self._start_states.add(start_state)

    def add_final_state(self, final_state: Any):
        """ Add a final state

        Parameters
        ----------
        final_state : any
            The final state to add
        """
        self._final_states.add(final_state)
        self._states.add(final_state)

    def translate(self, input_word: Iterable[Any], max_length: int = -1) -> \
            Iterable[Any]:
        """ Translate a string into another using the FST

        Each translation is generated once. An output symbol "epsilon" \
        stands for the empty word and is not written.

        Parameters
        ----------
        input_word : iterable of any
            The word to translate
        max_length : int, optional
            The maximum size of the output word, to prevent infinite \
            generation due to epsilon transitions. Only translations of at \
            most max_length symbols are generated. -1 (default) means no \
            limit.

        Returns
        ----------
        output_word : iterable of any
            The translation of the input word
        """
        input_word = tuple(input_word)
        # (position in the input, generated so far, current_state)
        to_process = []
        seen = set()
        translations = set()
        for start_state in self._start_states:
            to_process.append((0, (), start_state))
        while to_process:
            configuration = to_process.pop()
            if configuration in seen:
                continue
            seen.add(configuration)
            position, generated, current_state = configuration
            if position == len(input_word) and \
                    current_state in self._final_states and \
                    generated not in translations:
                translations.add(generated)
                yield list(generated)
            for next_configuration in self._get_next_configurations(
                    input_word, configuration):
                if max_length == -1 or \
                        len(next_configuration[1]) <= max_length:
                    to_process.append(next_configuration)

    def _get_next_configurations(self, input_word, configuration):
        """ Gives the configurations reachable with one transition """
        position, generated, current_state = configuration
        next_steps = []
        # We try to read an input
        if position < len(input_word):
            for next_state, output_string in self._delta.get(
                    (current_state, input_word[position]), []):
                next_steps.append((position + 1, next_state, output_string))
        # We try to read an epsilon transition
        for next_state, output_string in self._delta.get(
                (current_state, "epsilon"), []):
            next_steps.append((position, next_state, output_string))
        for next_position, next_state, output_string in next_steps:
            yield (next_position,
                   generated + tuple(symbol for symbol in output_string
                                     if symbol != "epsilon"),
                   next_state)

    def intersection(self, indexed_grammar):
        """ Compute the intersection with an other object

        The result generates the translations of the words of the indexed \
        grammar.

        Equivalent to:
          >> fst and indexed_grammar
        """
        rules = indexed_grammar.rules
        new_rules = [EndRule("T", "epsilon")]
        self._extract_consumption_rules_intersection(rules, new_rules)
        self._extract_indexed_grammar_rules_intersection(rules, new_rules)
        self._extract_terminals_intersection(rules, new_rules)
        self._extract_epsilon_transitions_intersection(new_rules)
        self._extract_fst_delta_intersection(new_rules)
        self._extract_fst_epsilon_intersection(new_rules)
        self._extract_fst_duplication_rules_intersection(
            new_rules, indexed_grammar.start_variable)
        rules = Rules(new_rules, rules.optim)
        return IndexedGrammar(rules).remove_useless_rules()

    def _extract_fst_duplication_rules_intersection(
            self, new_rules, start_variable):
        for state_p in self._final_states:
            for start_state in self._start_states:
                new_rules.append(DuplicationRule(
                    "S",
                    _non_terminal_name(start_state, start_variable, state_p),
                    "T"))

    def _extract_fst_epsilon_intersection(self, new_rules):
        for state_p in self._states:
            new_rules.append(EndRule(
                _terminal_name(state_p, "epsilon", state_p),
                "epsilon"))

    def _extract_fst_delta_intersection(self, new_rules):
        for (state_p, terminal), transitions in self._delta.items():
            for index, (state_q, output) in enumerate(transitions):
                name = _terminal_name(state_p, terminal, state_q)
                output = [symbol for symbol in output if symbol != "epsilon"]
                if len(output) <= 1:
                    new_rules.append(
                        EndRule(name, output[0] if output else "epsilon"))
                    continue
                # The output word is generated symbol by symbol
                prefix = (state_p, terminal, state_q, index)
                symbol_names = [str(prefix + ("output", position))
                                for position in range(len(output))]
                for symbol_name, symbol in zip(symbol_names, output):
                    new_rules.append(EndRule(symbol_name, symbol))
                for position in range(len(output) - 2):
                    rest_name = str(prefix + ("rest", position))
                    new_rules.append(DuplicationRule(
                        name, symbol_names[position], rest_name))
                    name = rest_name
                new_rules.append(DuplicationRule(
                    name, symbol_names[-2], symbol_names[-1]))

    def _extract_epsilon_transitions_intersection(self, new_rules):
        for state_p in self._states:
            for state_q in self._states:
                for state_r in self._states:
                    new_rules.append(DuplicationRule(
                        _terminal_name(state_p, "epsilon", state_q),
                        _terminal_name(state_p, "epsilon", state_r),
                        _terminal_name(state_r, "epsilon", state_q)))

    def _extract_indexed_grammar_rules_intersection(self, rules, new_rules):
        for rule in rules.rules:
            if rule.is_duplication():
                self._extract_duplication_rule_intersection(rule, new_rules)
            elif rule.is_production():
                for state_p in self._states:
                    for state_q in self._states:
                        new_rules.append(ProductionRule(
                            _non_terminal_name(state_p, rule.left_term,
                                               state_q),
                            _non_terminal_name(state_p, rule.right_term,
                                               state_q),
                            rule.production))
            elif rule.is_end_rule():
                for state_p in self._states:
                    for state_q in self._states:
                        new_rules.append(DuplicationRule(
                            _non_terminal_name(state_p, rule.left_term,
                                               state_q),
                            _terminal_name(state_p, rule.right_term,
                                           state_q),
                            "T"))

    def _extract_duplication_rule_intersection(self, rule, new_rules):
        for state_p in self._states:
            for state_q in self._states:
                for state_r in self._states:
                    new_rules.append(DuplicationRule(
                        _non_terminal_name(state_p, rule.left_term,
                                           state_q),
                        _non_terminal_name(state_p, rule.right_terms[0],
                                           state_r),
                        _non_terminal_name(state_r, rule.right_terms[1],
                                           state_q)))

    def _extract_terminals_intersection(self, rules, new_rules):
        terminals = rules.terminals
        for terminal in terminals:
            for state_p in self._states:
                for state_q in self._states:
                    for state_r in self._states:
                        new_rules.append(DuplicationRule(
                            _terminal_name(state_p, terminal, state_q),
                            _terminal_name(state_p, "epsilon", state_r),
                            _terminal_name(state_r, terminal, state_q)))
                        new_rules.append(DuplicationRule(
                            _terminal_name(state_p, terminal, state_q),
                            _terminal_name(state_p, terminal, state_r),
                            _terminal_name(state_r, "epsilon", state_q)))

    def _extract_consumption_rules_intersection(self, rules, new_rules):
        consumptions = rules.consumption_rules
        for consumption_rule in consumptions:
            for consumption in consumptions[consumption_rule]:
                for state_r in self._states:
                    for state_s in self._states:
                        new_rules.append(ConsumptionRule(
                            consumption.f_parameter,
                            _non_terminal_name(state_r,
                                               consumption.left_term,
                                               state_s),
                            _non_terminal_name(state_r, consumption.right,
                                               state_s)))

    def __and__(self, other):
        return self.intersection(other)

    def union(self, other_fst):
        """
        Makes the union of two fst
        Parameters
        ----------
        other_fst : :class:`~pyformlang.fst.FST`
            The other FST

        Returns
        -------
        union_fst : :class:`~pyformlang.fst.FST`
            A new FST which is the union of the two given FST

        """
        state_renaming = self._get_state_renaming(other_fst)
        union_fst = FST()
        # pylint: disable=protected-access
        self._copy_into(union_fst, state_renaming, 0)
        other_fst._copy_into(union_fst, state_renaming, 1)
        return union_fst

    def __or__(self, other_fst):
        """
        Makes the union of two fst
        Parameters
        ----------
        other_fst : :class:`~pyformlang.fst.FST`
            The other FST

        Returns
        -------
        union_fst : :class:`~pyformlang.fst.FST`
            A new FST which is the union of the two given FST

        """
        return self.union(other_fst)

    def _copy_into(self, union_fst, state_renaming, idx):
        self._add_extremity_states_to(union_fst, state_renaming, idx)
        self._add_transitions_to(union_fst, state_renaming, idx)

    def _add_transitions_to(self, union_fst, state_renaming, idx):
        for head, transition in self.transitions.items():
            s_from, input_symbol = head
            for s_to, output_symbols in transition:
                union_fst.add_transition(
                    state_renaming.get_name(s_from, idx),
                    input_symbol,
                    state_renaming.get_name(s_to, idx),
                    output_symbols)

    def _add_extremity_states_to(self, union_fst, state_renaming, idx):
        self._add_start_states_to(union_fst, state_renaming, idx)
        self._add_final_states_to(union_fst, state_renaming, idx)

    def _add_final_states_to(self, union_fst, state_renaming, idx):
        for state in self.final_states:
            union_fst.add_final_state(state_renaming.get_name(state, idx))

    def _add_start_states_to(self, union_fst, state_renaming, idx):
        for state in self.start_states:
            union_fst.add_start_state(state_renaming.get_name(state, idx))

    def concatenate(self, other_fst):
        """
        Makes the concatenation of two fst
        Parameters
        ----------
        other_fst : :class:`~pyformlang.fst.FST`
            The other FST

        Returns
        -------
        fst_concatenate : :class:`~pyformlang.fst.FST`
            A new FST which is the concatenation of the two given FST

        """
        state_renaming = self._get_state_renaming(other_fst)
        fst_concatenate = FST()
        self._add_start_states_to(fst_concatenate, state_renaming, 0)
        # pylint: disable=protected-access
        other_fst._add_final_states_to(fst_concatenate, state_renaming, 1)
        self._add_transitions_to(fst_concatenate, state_renaming, 0)
        other_fst._add_transitions_to(fst_concatenate, state_renaming, 1)
        for final_state in self.final_states:
            for start_state in other_fst.start_states:
                fst_concatenate.add_transition(
                    state_renaming.get_name(final_state, 0),
                    "epsilon",
                    state_renaming.get_name(start_state, 1),
                    []
                )
        return fst_concatenate

    def __add__(self, other):
        """
        Makes the concatenation of two fst
        Parameters
        ----------
        other : :class:`~pyformlang.fst.FST`
            The other FST

        Returns
        -------
        fst_concatenate : :class:`~pyformlang.fst.FST`
            A new FST which is the concatenation of the two given FST

        """
        return self.concatenate(other)

    def _get_state_renaming(self, other_fst):
        state_renaming = FSTStateRemaining()
        state_renaming.add_states(list(self.states), 0)
        state_renaming.add_states(other_fst.states, 1)
        return state_renaming

    def kleene_star(self):
        """
        Computes the kleene star of the FST

        Returns
        -------
        fst_star : :class:`~pyformlang.fst.FST`
            A FST representing the kleene star of the FST
        """
        fst_star = FST()
        state_renaming = FSTStateRemaining()
        state_renaming.add_states(list(self.states), 0)
        self._add_final_states_to(fst_star, state_renaming, 0)
        self._add_transitions_to(fst_star, state_renaming, 0)
        # A new start state, which is also final: it accepts the empty word
        # and starts the first iteration. It must not be the target of any
        # transition, otherwise we could stop in the middle of an iteration.
        new_start_state = "start_star"
        counter = 0
        while new_start_state in self.states:
            new_start_state = "start_star" + str(counter)
            counter += 1
        fst_star.add_start_state(new_start_state)
        fst_star.add_final_state(new_start_state)
        for start_state in self.start_states:
            fst_star.add_transition(
                new_start_state,
                "epsilon",
                state_renaming.get_name(start_state, 0),
                []
            )
        for final_state in self.final_states:
            for start_state in self.start_states:
                fst_star.add_transition(
                    state_renaming.get_name(final_state, 0),
                    "epsilon",
                    state_renaming.get_name(start_state, 0),
                    []
                )
        return fst_star

    def to_networkx(self) -> nx.MultiDiGraph:
        """
        Transform the current fst into a networkx graph

        Returns
        -------
        graph :  networkx.MultiDiGraph
            A networkx MultiDiGraph representing the fst

        """
        graph = nx.MultiDiGraph()
        for state in self._states:
            graph.add_node(state,
                           is_start=state in self.start_states,
                           is_final=state in self.final_states,
                           peripheries=2 if state in self.final_states else 1,
                           label=state)
            if state in self.start_states:
                graph.add_node("starting_" + str(state),
                               label="",
                               shape=None,
                               height=.0,
                               width=.0)
                graph.add_edge("starting_" + str(state),
                               state)
        for s_from, input_symbol in self._delta:
            for s_to, output_symbols in self._delta[(s_from, input_symbol)]:
                graph.add_edge(
                    s_from,
                    s_to,
                    label=(json.dumps(input_symbol) + " -> " +
                           json.dumps(output_symbols)))
        return graph

    @classmethod
    def from_networkx(cls, graph):
        """
        Import a networkx graph into an finite state transducer. \
        The imported graph requires to have the good format, i.e. to come \
        from the function to_networkx

        Parameters
        ----------
        graph :
            The graph representation of the FST

        Returns
        -------
        enfa :
            A FST read from the graph

        TODO
        -------
        * Explain the format
        """
        fst = FST()
        for s_from in graph:
            for s_to in graph[s_from]:
                for transition in graph[s_from][s_to].values():
                    if "label" in transition:
                        in_symbol, out_symbols = transition["label"].split(
                            " -> ")
                        in_symbol = json.loads(in_symbol)
                        out_symbols = json.loads(out_symbols)
                        fst.add_transition(s_from,
                                           in_symbol,
                                           s_to,
                                           out_symbols)
        for node in graph.nodes:
            if graph.nodes[node].get("is_start", False):
                fst.add_start_state(node)
            if graph.nodes[node].get("is_final", False):
                fst.add_final_state(node)
        return fst

    def write_as_dot(self, filename):
        """
        Write the FST in dot format into a file

        Parameters
        ----------
        filename : str
            The filename where to write the dot file

        """
        write_dot(self.to_networkx(), filename)


def _non_terminal_name(state_p, non_terminal, state_q):
    """ Name of a non-terminal of the indexed grammar in the intersection """
    return str((state_p, "non_terminal", non_terminal, state_q))


def _terminal_name(state_p, terminal, state_q):
    """ Name of a terminal of the indexed grammar in the intersection """
    return str((state_p, "terminal", terminal, state_q))


class FSTStateRemaining:
    """Class for remaining the states in FST"""

    def __init__(self):
        self._state_renaming = {}
        self._seen_states = set()

    def add_state(self, state, idx):
        """
        Add a state
        Parameters
        ----------
        state : str
            The state to add
        idx : int
            The index of the FST
        """
        if state in self._seen_states:
            counter = 0
            new_state = str(state) + str(counter)
            while new_state in self._seen_states:
                counter += 1
                new_state = str(state) + str(counter)
            self._state_renaming[(state, idx)] = new_state
            self._seen_states.add(new_state)
        else:
            self._state_renaming[(state, idx)] = state
            self._seen_states.add(state)

    def add_states(self, states, idx):
        """
        Add states
        Parameters
        ----------
        states : list of str
            The states to add
        idx : int
            The index of the FST
        """
        for state in states:
            self.add_state(state, idx)

    def get_name(self, state, idx):
        """
        Get the renaming.

        Parameters
        ----------
        state : str
            The state to rename
        idx : int
            The index of the FST

        Returns
        -------
        new_name : str
            The new name of the state
        """
        return self._state_renaming[(state, idx)]
