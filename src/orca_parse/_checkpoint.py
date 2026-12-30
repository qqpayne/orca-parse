"""Trusted, same-build snapshots of the live parser object graph."""

from io import BytesIO
from pickle import Pickler, Unpickler
from typing import TYPE_CHECKING

from .calculations.builder import _ENTER_HOOKS
from .calculations.grammar import CALCULATION_GRAMMAR, TERMINATION_GRAMMAR
from .core.syntax import Expr

if TYPE_CHECKING:
    from .parser import Parser

# Bump when changing the grammar, handlers or serialized state.
_HEADER = b"orca-parse\x00\x02"


def _static_objects() -> tuple[object, ...]:
    # Expr keys are compared by identity. Visit each shared expression once
    # in declaration order so a new process assigns the same indices.
    expressions: dict[Expr, None] = {}

    def visit(expr: Expr) -> None:
        if expr in expressions:
            return
        expressions[expr] = None
        for part in expr.parts:
            if isinstance(part, Expr):
                visit(part)

    grammars = (CALCULATION_GRAMMAR, TERMINATION_GRAMMAR)
    for grammar in grammars:
        visit(grammar.root)
    return (*grammars, _ENTER_HOOKS, *expressions)


_STATIC = _static_objects()
_INDEX = {id(obj): index for index, obj in enumerate(_STATIC)}


class _Writer(Pickler):
    def persistent_id(self, obj: object) -> int | None:
        return _INDEX.get(id(obj))


class _Reader(Unpickler):
    def persistent_load(self, pid: object) -> object:
        if not isinstance(pid, int) or not 0 <= pid < len(_STATIC):
            raise ValueError("Unknown parser checkpoint reference")
        return _STATIC[pid]


def dump(parser: "Parser") -> bytes:
    stream = BytesIO()
    stream.write(_HEADER)
    _Writer(stream, protocol=5).dump(parser)
    return stream.getvalue()


def load(data: bytes) -> object:
    stream = BytesIO(data)
    if stream.read(len(_HEADER)) != _HEADER:
        raise ValueError("Unsupported parser checkpoint")
    return _Reader(stream).load()
