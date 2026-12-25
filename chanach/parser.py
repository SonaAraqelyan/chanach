"""Շարահյուսական վերլուծիչ (ռեկուրսիվ վայրէջք) և աբստրակտ շարահյուսական ծառ։

Քերականությունը (EBNF).

    program    = { automaton | recognize } EOF .
    automaton  = "automaton" IDENT "{" { clause ";" } "}" .
    clause     = "alphabet" STRING
               | "states" names
               | "start" IDENT
               | "final" names
               | IDENT "->" IDENT "on" STRING .
    names      = IDENT { "," IDENT } .
    recognize  = "recognize" IDENT STRING { "," STRING } ";" .
"""

from .errors import ChanachError, show
from .lexer import tokenize


class Lexeme:
    """Տեքստ՝ իր դիրքով աղբյուրում (սխալների մասին հաղորդելու համար)։"""

    def __init__(self, text, line, col):
        self.text = text
        self.line = line
        self.col = col


class Transition:
    def __init__(self, source, target, symbols):
        self.source = source
        self.target = target
        self.symbols = symbols


class Automaton:
    def __init__(self, name):
        self.name = name
        self.alphabet = None
        self.states = []
        self.start = None
        self.finals = []
        self.transitions = []


class Recognize:
    def __init__(self, automaton, words):
        self.automaton = automaton
        self.words = words


class Program:
    def __init__(self, automata, commands):
        self.automata = automata
        self.commands = commands


def describe(token):
    if token.kind == "EOF":
        return "ֆայլի վերջ"
    if token.kind == "IDENT":
        return "'{}' անունը".format(token.value)
    if token.kind == "STRING":
        return "\"{}\" տողը".format(show(token.value))
    return "'{}'".format(token.value)


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos]

    def advance(self):
        token = self.tokens[self.pos]
        if token.kind != "EOF":
            self.pos += 1
        return token

    def error(self, expected):
        token = self.peek()
        return ChanachError(
            "սպասվում էր {}, բայց հանդիպեց {}".format(expected, describe(token)),
            token.line, token.col)

    def expect(self, kind, expected):
        if self.peek().kind != kind:
            raise self.error(expected)
        return self.advance()

    def lexeme(self, kind, expected):
        token = self.expect(kind, expected)
        return Lexeme(token.value, token.line, token.col)

    def parse_program(self):
        automata, commands = [], []
        while self.peek().kind != "EOF":
            kind = self.peek().kind
            if kind == "automaton":
                automata.append(self.parse_automaton())
            elif kind == "recognize":
                commands.append(self.parse_recognize())
            else:
                raise self.error("'automaton' կամ 'recognize'")
        return Program(automata, commands)

    def parse_automaton(self):
        self.advance()
        automaton = Automaton(self.lexeme("IDENT", "ավտոմատի անուն"))
        self.expect("{", "'{'")
        while self.peek().kind != "}":
            self.parse_clause(automaton)
            self.expect(";", "';'")
        self.advance()
        return automaton

    def parse_clause(self, automaton):
        token = self.peek()
        if token.kind == "alphabet":
            self.advance()
            if automaton.alphabet is not None:
                raise ChanachError("այբուբենն արդեն սահմանված է", token.line, token.col)
            automaton.alphabet = self.lexeme("STRING", "այբուբենի տող")
        elif token.kind == "states":
            self.advance()
            automaton.states.extend(self.names())
        elif token.kind == "start":
            self.advance()
            if automaton.start is not None:
                raise ChanachError("սկզբնական վիճակն արդեն սահմանված է", token.line, token.col)
            automaton.start = self.lexeme("IDENT", "վիճակի անուն")
        elif token.kind == "final":
            self.advance()
            automaton.finals.extend(self.names())
        elif token.kind == "IDENT":
            source = self.lexeme("IDENT", "վիճակի անուն")
            self.expect("->", "'->'")
            target = self.lexeme("IDENT", "վիճակի անուն")
            self.expect("on", "'on'")
            symbols = self.lexeme("STRING", "նիշերի տող")
            automaton.transitions.append(Transition(source, target, symbols))
        else:
            raise self.error("'alphabet', 'states', 'start', 'final', անցում կամ '}'")

    def names(self):
        result = [self.lexeme("IDENT", "վիճակի անուն")]
        while self.peek().kind == ",":
            self.advance()
            result.append(self.lexeme("IDENT", "վիճակի անուն"))
        return result

    def parse_recognize(self):
        self.advance()
        name = self.lexeme("IDENT", "ավտոմատի անուն")
        words = [self.lexeme("STRING", "տող")]
        while self.peek().kind == ",":
            self.advance()
            words.append(self.lexeme("STRING", "տող"))
        self.expect(";", "';'")
        return Recognize(name, words)


def parse(text):
    return Parser(tokenize(text)).parse_program()
