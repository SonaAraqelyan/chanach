import io
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout

from chanach import ChanachError, check, parse, run
from chanach.__main__ import main
from chanach.lexer import tokenize

EXAMPLES = os.path.join(os.path.dirname(__file__), os.pardir, "examples")

EVEN_ZEROS = """
automaton EvenZeros {
    alphabet "01";
    states even, odd;
    start even;
    final even;
    even -> odd  on "0";
    even -> even on "1";
    odd  -> even on "0";
    odd  -> odd  on "1";
}
recognize EvenZeros "00", "0";
"""


def build(text):
    automata, diagnostics = check(parse(text))
    return automata, diagnostics


def errors(text):
    return [d.message for d in build(text)[1] if d.is_error]


def warnings(text):
    return [d.message for d in build(text)[1] if not d.is_error]


class LexerTest(unittest.TestCase):
    def test_tokens(self):
        kinds = [t.kind for t in tokenize('automaton A { a -> b on "x\\n"; } # comment')]
        self.assertEqual(kinds, ["automaton", "IDENT", "{", "IDENT", "->", "IDENT",
                                 "on", "STRING", ";", "}", "EOF"])

    def test_escapes(self):
        token = tokenize(r'"a\"b\\c\td"')[0]
        self.assertEqual(token.value, 'a"b\\c\td')

    def test_positions(self):
        token = tokenize("\n\n   name")[0]
        self.assertEqual((token.line, token.col), (3, 4))

    def test_unterminated_string(self):
        with self.assertRaises(ChanachError) as ctx:
            tokenize('recognize A "abc\n')
        self.assertEqual((ctx.exception.line, ctx.exception.col), (1, 13))

    def test_unknown_character(self):
        with self.assertRaises(ChanachError):
            tokenize("automaton A { @ }")


class ParserTest(unittest.TestCase):
    def test_program(self):
        program = parse(EVEN_ZEROS)
        self.assertEqual(len(program.automata), 1)
        automaton = program.automata[0]
        self.assertEqual(automaton.name.text, "EvenZeros")
        self.assertEqual([s.text for s in automaton.states], ["even", "odd"])
        self.assertEqual(len(automaton.transitions), 4)
        self.assertEqual([w.text for w in program.commands[0].words], ["00", "0"])

    def test_missing_semicolon(self):
        with self.assertRaises(ChanachError) as ctx:
            parse('automaton A { alphabet "a" states s; }')
        self.assertIn("';'", ctx.exception.message)

    def test_unclosed_brace(self):
        with self.assertRaises(ChanachError) as ctx:
            parse('automaton A { alphabet "a";')
        self.assertIn("ֆայլի վերջ", ctx.exception.message)

    def test_duplicate_start(self):
        with self.assertRaises(ChanachError):
            parse("automaton A { start a; start b; }")


class CheckerTest(unittest.TestCase):
    def test_valid(self):
        automata, diagnostics = build(EVEN_ZEROS)
        self.assertEqual(diagnostics, [])
        dfa = automata["EvenZeros"]
        self.assertEqual(dfa.delta[("even", "0")], "odd")
        self.assertEqual(dfa.finals, {"even"})

    def test_nondeterministic(self):
        found = errors('automaton A { alphabet "a"; states p, q; start p; final q;'
                       ' p -> q on "a"; p -> p on "a"; }')
        self.assertTrue(any("դետերմինացված չէ" in e for e in found))

    def test_undeclared_state(self):
        found = errors('automaton A { alphabet "a"; states p; start x; final p; }')
        self.assertEqual(found, ["'x' վիճակը հայտարարված չէ"])

    def test_symbol_outside_alphabet(self):
        found = errors('automaton A { alphabet "a"; states p; start p; final p;'
                       ' p -> p on "b"; }')
        self.assertEqual(found, ["'b' նիշը 'A' ավտոմատի այբուբենում չէ"])

    def test_missing_parts(self):
        found = errors("automaton A { }")
        self.assertEqual(len(found), 3)  # այբուբեն, վիճակներ, սկզբնական վիճակ

    def test_duplicate_automaton(self):
        text = 'automaton A { alphabet "a"; states p; start p; final p; }'
        self.assertTrue(errors(text + text))

    def test_unknown_automaton(self):
        self.assertEqual(errors('recognize B "a";'), ["'B' անունով ավտոմատ սահմանված չէ"])

    def test_warnings(self):
        found = warnings('automaton A { alphabet "aa"; states p, q; start p; }')
        self.assertEqual(len(found), 3)  # կրկնվող նիշ, վերջնական չկա, q անհասանելի

    def test_errors_example(self):
        with open(os.path.join(EXAMPLES, "errors.chn"), encoding="utf-8") as f:
            self.assertEqual(len(errors(f.read())), 5)


class InterpreterTest(unittest.TestCase):
    def setUp(self):
        self.dfa = build(EVEN_ZEROS)[0]["EvenZeros"]

    def test_accept(self):
        for word in ["", "1", "00", "0101", "1001"]:
            self.assertTrue(run(self.dfa, word).accepted, word)

    def test_reject(self):
        for word in ["0", "000", "1000"]:
            self.assertFalse(run(self.dfa, word).accepted, word)

    def test_path(self):
        self.assertEqual(run(self.dfa, "010").path, ["even", "odd", "odd", "even"])

    def test_symbol_outside_alphabet(self):
        result = run(self.dfa, "0x")
        self.assertFalse(result.accepted)
        self.assertIn("այբուբենում չէ", result.reason)

    def test_missing_transition(self):
        dfa = build('automaton A { alphabet "ab"; states p; start p; final p;'
                    ' p -> p on "a"; }')[0]["A"]
        result = run(dfa, "ab")
        self.assertFalse(result.accepted)
        self.assertIn("անցում չկա", result.reason)


class MainTest(unittest.TestCase):
    def call(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_binary_example(self):
        code, out, _ = self.call(os.path.join(EXAMPLES, "binary.chn"))
        self.assertEqual(code, 0)
        self.assertIn('ԵրեքիԲազմապատիկ("1001"): ընդունված է', out)
        self.assertIn('ԵրեքիԲազմապատիկ("111"): մերժված է', out)

    def test_run_option(self):
        code, out, _ = self.call(os.path.join(EXAMPLES, "tokens.chn"), "-r", "Real", "2.5")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), 'Real("2.5"): ընդունված է')

    def test_errors_example(self):
        code, _, err = self.call(os.path.join(EXAMPLES, "errors.chn"))
        self.assertEqual(code, 1)
        self.assertIn("errors.chn:11:15: սխալ:", err)

    def test_dot(self):
        code, out, _ = self.call(os.path.join(EXAMPLES, "binary.chn"), "--dot", "EvenZeros")
        self.assertEqual(code, 0)
        self.assertIn('"even" [shape=doublecircle];', out)


if __name__ == "__main__":
    unittest.main()
