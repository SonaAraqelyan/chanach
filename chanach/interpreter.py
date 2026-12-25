"""Ինտերպրետատոր. տրված տողը «ճանաչում» է ավտոմատով։"""

from .errors import show


class Result:
    def __init__(self, accepted, path, reason=None):
        self.accepted = accepted
        self.path = path      # անցած վիճակների հաջորդականությունը
        self.reason = reason  # մերժման պատճառը


def run(dfa, word):
    state = dfa.start
    path = [state]
    for position, ch in enumerate(word, 1):
        if ch not in dfa.alphabet:
            return Result(False, path, "'{}' նիշը (դիրք {}) այբուբենում չէ"
                          .format(show(ch), position))
        following = dfa.delta.get((state, ch))
        if following is None:
            return Result(False, path, "'{}' վիճակից '{}' նիշով (դիրք {}) անցում չկա"
                          .format(state, show(ch), position))
        state = following
        path.append(state)
    if state in dfa.finals:
        return Result(True, path)
    return Result(False, path, "'{}' վիճակը վերջնական չէ".format(state))


def format_trace(word, path):
    parts = [path[0]]
    for i in range(1, len(path)):
        parts.append("--{}--> {}".format(show(word[i - 1]), path[i]))
    return " ".join(parts)


def to_dot(dfa):
    """Ավտոմատի գրաֆը Graphviz DOT ձևաչափով։"""
    def quote(text):
        return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'

    lines = ["digraph {} {{".format(quote(dfa.name)),
             "  rankdir=LR;",
             "  __start [shape=point];"]
    for state in dfa.states:
        shape = "doublecircle" if state in dfa.finals else "circle"
        lines.append("  {} [shape={}];".format(quote(state), shape))
    lines.append("  __start -> {};".format(quote(dfa.start)))

    edges = {}
    for (source, ch), target in dfa.delta.items():
        edges.setdefault((source, target), []).append(ch)
    for (source, target), symbols in edges.items():
        label = ",".join(show(ch) for ch in sorted(symbols, key=dfa.alphabet.index))
        lines.append("  {} -> {} [label={}];".format(quote(source), quote(target), quote(label)))
    lines.append("}")
    return "\n".join(lines)
