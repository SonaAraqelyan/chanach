"""Ճանաչ — վերջավոր ավտոմատների նկարագրման լեզու և ինտերպրետատոր։"""

from .checker import check
from .errors import ChanachError
from .interpreter import run
from .parser import parse

__all__ = ["parse", "check", "run", "ChanachError"]
