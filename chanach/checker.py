"""Իմաստային ստուգում. ծառից կառուցում է դետերմինացված վերջավոր ավտոմատներ։"""

from collections import deque

from .errors import Diagnostic, show


class DFA:
    def __init__(self, name, alphabet, states, start, finals, delta):
        self.name = name
        self.alphabet = alphabet  # str, առանց կրկնությունների
        self.states = states      # list, հայտարարման կարգով
        self.start = start
        self.finals = finals      # set
        self.delta = delta        # {(վիճակ, նիշ): վիճակ}


class Checker:
    def __init__(self):
        self.diagnostics = []

    def error(self, message, at):
        self.diagnostics.append(Diagnostic(Diagnostic.ERROR, message, at.line, at.col))

    def warning(self, message, at):
        self.diagnostics.append(Diagnostic(Diagnostic.WARNING, message, at.line, at.col))

    def error_count(self):
        return sum(1 for d in self.diagnostics if d.is_error)

    def check_program(self, program):
        automata = {}
        declared = set()
        for node in program.automata:
            name = node.name.text
            if name in declared:
                self.error("'{}' անունով ավտոմատն արդեն սահմանված է".format(name), node.name)
                continue
            declared.add(name)
            dfa = self.check_automaton(node)
            if dfa is not None:
                automata[name] = dfa

        for command in program.commands:
            if command.automaton.text not in declared:
                self.error("'{}' անունով ավտոմատ սահմանված չէ".format(command.automaton.text),
                           command.automaton)

        self.diagnostics.sort(key=lambda d: (d.line, d.col))
        return automata

    def check_automaton(self, node):
        name = node.name.text
        errors_before = self.error_count()

        alphabet = self.check_alphabet(node)
        states = self.check_states(node)
        known = set(states)

        start = None
        if node.start is None:
            self.error("'{}' ավտոմատի սկզբնական վիճակը սահմանված չէ".format(name), node.name)
        elif self.is_known(node.start, known):
            start = node.start.text

        finals = set()
        for final in node.finals:
            if not self.is_known(final, known):
                continue
            if final.text in finals:
                self.warning("'{}' վիճակը կրկին է նշված որպես վերջնական".format(final.text), final)
            finals.add(final.text)
        if not node.finals:
            self.warning("'{}' ավտոմատը վերջնական վիճակներ չունի. "
                         "այն ոչ մի տող չի ճանաչի".format(name), node.name)

        delta = self.check_transitions(node, alphabet, known)

        if self.error_count() > errors_before:
            return None

        reachable = self.reachable(start, delta)
        for state in node.states:
            if state.text not in reachable:
                reachable.add(state.text)  # մեկ անգամ զգուշացնելու համար
                self.warning("'{}' վիճակն անհասանելի է սկզբնական վիճակից".format(state.text), state)

        return DFA(name, alphabet, states, start, finals, delta)

    def check_alphabet(self, node):
        if node.alphabet is None:
            self.error("'{}' ավտոմատի այբուբենը սահմանված չէ".format(node.name.text), node.name)
            return ""
        if node.alphabet.text == "":
            self.error("այբուբենը դատարկ է", node.alphabet)
            return ""
        symbols = []
        for ch in node.alphabet.text:
            if ch in symbols:
                self.warning("'{}' նիշն այբուբենում կրկնվում է".format(show(ch)), node.alphabet)
            else:
                symbols.append(ch)
        return "".join(symbols)

    def check_states(self, node):
        if not node.states:
            self.error("'{}' ավտոմատի վիճակները սահմանված չեն".format(node.name.text), node.name)
        states = []
        for state in node.states:
            if state.text in states:
                self.error("'{}' վիճակն արդեն հայտարարված է".format(state.text), state)
            else:
                states.append(state.text)
        return states

    def is_known(self, state, known):
        if state.text in known:
            return True
        self.error("'{}' վիճակը հայտարարված չէ".format(state.text), state)
        return False

    def check_transitions(self, node, alphabet, known):
        delta = {}
        for transition in node.transitions:
            source, target, symbols = transition.source, transition.target, transition.symbols
            ok = self.is_known(source, known)
            ok = self.is_known(target, known) and ok
            if symbols.text == "":
                self.error("անցման նիշերի տողը դատարկ է", symbols)
                ok = False
            if not ok:
                continue
            for ch in symbols.text:
                if alphabet and ch not in alphabet:
                    self.error("'{}' նիշը '{}' ավտոմատի այբուբենում չէ"
                               .format(show(ch), node.name.text), symbols)
                    continue
                key = (source.text, ch)
                previous = delta.get(key)
                if previous is None:
                    delta[key] = target.text
                elif previous == target.text:
                    self.warning("'{}' -> '{}' անցումը '{}' նիշով կրկնվում է"
                                 .format(source.text, target.text, show(ch)), symbols)
                else:
                    self.error("ավտոմատը դետերմինացված չէ. '{}' վիճակից '{}' նիշով "
                               "կա անցում և՛ '{}', և՛ '{}' վիճակներին"
                               .format(source.text, show(ch), previous, target.text), symbols)
        return delta

    @staticmethod
    def reachable(start, delta):
        seen = {start}
        queue = deque([start])
        while queue:
            state = queue.popleft()
            for (source, _), target in delta.items():
                if source == state and target not in seen:
                    seen.add(target)
                    queue.append(target)
        return seen


def check(program):
    """Վերադարձնում է (անուն -> DFA բառարան, ախտորոշումների ցուցակ)։"""
    checker = Checker()
    automata = checker.check_program(program)
    return automata, checker.diagnostics
