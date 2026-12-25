"""Հրամանային տողի ինտերֆեյս. python3 -m chanach ֆայլ.chn"""

import argparse
import sys

from .checker import check
from .errors import ChanachError, show
from .interpreter import format_trace, run, to_dot
from .parser import parse


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="chanach",
        description="Ճանաչ — վերջավոր ավտոմատների նկարագրման լեզվի ինտերպրետատոր")
    ap.add_argument("file", help="ծրագրի ֆայլը (.chn)")
    ap.add_argument("-t", "--trace", action="store_true",
                    help="ցույց տալ անցած վիճակների հաջորդականությունը")
    ap.add_argument("-r", "--run", nargs="+", metavar="ԱՐԳ",
                    help="ԱՎՏՈՄԱՏ ԲԱՌ... — ֆայլի recognize հրամանների փոխարեն "
                         "ճանաչել հրամանային տողում տրված բառերը")
    ap.add_argument("--dot", metavar="ԱՎՏՈՄԱՏ",
                    help="արտածել ավտոմատի գրաֆը Graphviz DOT ձևաչափով")
    args = ap.parse_args(argv)

    try:
        with open(args.file, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print("{}: չհաջողվեց կարդալ ֆայլը: {}".format(args.file, e.strerror), file=sys.stderr)
        return 2

    try:
        program = parse(text)
    except ChanachError as e:
        print("{}:{}".format(args.file, e), file=sys.stderr)
        return 1

    automata, diagnostics = check(program)
    for diagnostic in diagnostics:
        print("{}:{}".format(args.file, diagnostic), file=sys.stderr)
    if any(d.is_error for d in diagnostics):
        return 1

    if args.dot is not None:
        if args.dot not in automata:
            print("'{}' անունով ավտոմատ սահմանված չէ".format(args.dot), file=sys.stderr)
            return 1
        print(to_dot(automata[args.dot]))
        return 0

    if args.run is not None:
        name, words = args.run[0], args.run[1:]
        if name not in automata:
            print("'{}' անունով ավտոմատ սահմանված չէ".format(name), file=sys.stderr)
            return 1
        commands = [(name, words)]
    else:
        commands = [(c.automaton.text, [w.text for w in c.words]) for c in program.commands]

    for name, words in commands:
        for word in words:
            result = run(automata[name], word)
            if result.accepted:
                print('{}("{}"): ընդունված է'.format(name, show(word)))
            else:
                print('{}("{}"): մերժված է — {}'.format(name, show(word), result.reason))
            if args.trace:
                print("    " + format_trace(word, result.path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
