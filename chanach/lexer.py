"""Բառային վերլուծիչ (lexer)։"""

from collections import namedtuple

from .errors import ChanachError

Token = namedtuple("Token", "kind value line col")

KEYWORDS = {"automaton", "alphabet", "states", "start", "final", "on", "recognize"}
PUNCTUATION = {"{", "}", ",", ";"}
ESCAPES = {"n": "\n", "t": "\t", "\\": "\\", '"': '"'}


class Lexer:
    def __init__(self, text):
        self.text = text
        self.pos = 0
        self.line = 1
        self.col = 1

    def peek(self, offset=0):
        p = self.pos + offset
        return self.text[p] if p < len(self.text) else ""

    def advance(self):
        ch = self.text[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def skip_blanks(self):
        while True:
            ch = self.peek()
            if ch and ch.isspace():
                self.advance()
            elif ch == "#":
                while self.peek() not in ("", "\n"):
                    self.advance()
            else:
                return

    def tokenize(self):
        tokens = []
        while True:
            self.skip_blanks()
            line, col = self.line, self.col
            ch = self.peek()
            if ch == "":
                tokens.append(Token("EOF", "", line, col))
                return tokens
            if ch.isalpha() or ch == "_":
                word = self.read_word()
                kind = word if word in KEYWORDS else "IDENT"
                tokens.append(Token(kind, word, line, col))
            elif ch == '"':
                tokens.append(Token("STRING", self.read_string(), line, col))
            elif ch == "-" and self.peek(1) == ">":
                self.advance()
                self.advance()
                tokens.append(Token("->", "->", line, col))
            elif ch in PUNCTUATION:
                self.advance()
                tokens.append(Token(ch, ch, line, col))
            else:
                raise ChanachError("անծանոթ նիշ '{}'".format(ch), line, col)

    def read_word(self):
        start = self.pos
        while self.peek() and (self.peek().isalnum() or self.peek() == "_"):
            self.advance()
        return self.text[start:self.pos]

    def read_string(self):
        line, col = self.line, self.col
        self.advance()  # բացող չակերտը
        chars = []
        while True:
            ch = self.peek()
            if ch in ("", "\n"):
                raise ChanachError("տողը փակված չէ", line, col)
            self.advance()
            if ch == '"':
                return "".join(chars)
            if ch == "\\":
                esc = self.peek()
                if esc not in ESCAPES:
                    raise ChanachError(
                        "անծանոթ escape հաջորդականություն '\\{}'".format(esc),
                        self.line, self.col - 1)
                self.advance()
                chars.append(ESCAPES[esc])
            else:
                chars.append(ch)


def tokenize(text):
    return Lexer(text).tokenize()
