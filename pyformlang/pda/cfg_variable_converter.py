"""A CFG Variable Converter"""

from pyformlang import cfg


class CFGVariableConverter:
    """A CFG Variable Converter

    Maps triples (state, stack symbol, state) to CFG variables. The mapping
    is local to the converter: nothing is stored on the given objects, so
    objects shared between several conversions cannot interfere.
    """

    # pylint: disable=unused-argument
    def __init__(self, states, stack_symbols):
        self._counter = 0
        # (state0, stack_symbol, state1) -> (is_valid, variable)
        self._conversions = {}

    def _create_new_variable(self, key, is_valid):
        variable = cfg.Variable(self._counter)
        self._counter += 1
        self._conversions[key] = (is_valid, variable)
        return variable

    def to_cfg_combined_variable(self, state0, stack_symbol, state1):
        """ Conversion used in the to_pda method """
        key = (state0, stack_symbol, state1)
        is_valid, variable = self._conversions.get(key, (False, None))
        if variable is None:
            return self._create_new_variable(key, is_valid)
        return variable

    def set_valid(self, state0, stack_symbol, state1):
        """Set valid"""
        key = (state0, stack_symbol, state1)
        _, variable = self._conversions.get(key, (False, None))
        self._conversions[key] = (True, variable)

    def is_valid_and_get(self, state0, stack_symbol, state1):
        """Check if valid and get"""
        key = (state0, stack_symbol, state1)
        is_valid, variable = self._conversions.get(key, (False, None))
        if not is_valid:
            return None
        if variable is None:
            return self._create_new_variable(key, True)
        return variable
