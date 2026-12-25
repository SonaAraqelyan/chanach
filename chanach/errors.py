"""Սխալների և ախտորոշումների (diagnostics) ներկայացումը։"""


class ChanachError(Exception):
    """Բառային կամ շարահյուսական սխալ. վերլուծությունը կանգ է առնում առաջինի վրա։"""

    def __init__(self, message, line, col):
        super().__init__(message)
        self.message = message
        self.line = line
        self.col = col

    def __str__(self):
        return "{}:{}: սխալ: {}".format(self.line, self.col, self.message)


class Diagnostic:
    """Իմաստային ստուգման արդյունք՝ սխալ կամ զգուշացում։"""

    ERROR = "սխալ"
    WARNING = "զգուշացում"

    def __init__(self, severity, message, line, col):
        self.severity = severity
        self.message = message
        self.line = line
        self.col = col

    @property
    def is_error(self):
        return self.severity == Diagnostic.ERROR

    def __str__(self):
        return "{}:{}: {}: {}".format(self.line, self.col, self.severity, self.message)


_VISIBLE = {"\n": "\\n", "\t": "\\t", "\\": "\\\\", '"': '\\"'}


def show(text):
    """Տեքստը ցուցադրելի դարձնել՝ հատուկ նիշերը փոխարինելով escape-ներով։"""
    return "".join(_VISIBLE.get(ch, ch) for ch in text)
