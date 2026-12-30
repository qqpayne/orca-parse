"""Incremental parser shared by streaming and batch consumers."""

from collections.abc import Iterable

from . import _checkpoint
from .calculations.builder import builder
from .calculations.grammar import (
    CALCULATION_GRAMMAR,
    TERMINATION_GRAMMAR,
    TERMINATION_MARKERS,
)
from .calculations.model import Calculation
from .calculations.tokens import OrcaBanner
from .core.source import Position, Source
from .core.syntax import Cursor
from .core.tokens import Token
from .lexer import lex, tokenize


def _next_token(line: str | Token, last: Position | None) -> Token:
    if isinstance(line, str):
        start = (
            Position(last.line + 1, last.offset, last.source)
            if last
            else Position(1, 0)
        )
        return tokenize(line, start)

    start, end = line.start, line.end
    if start.source != end.source or start.line > end.line or start.offset > end.offset:
        raise ValueError("Expected token bounds in source order")
    if last is not None and (
        start.source != last.source
        or start.line <= last.line
        or start.offset < last.offset
    ):
        raise ValueError("Expected tokens in source order from a single stream")
    return line


class Parser:
    """Feed one output line or token at a time and inspect the same tree throughout."""

    def __init__(self) -> None:
        self._cursor = Cursor(CALCULATION_GRAMMAR)
        self._calculation = Calculation()
        self._builder = builder(self._calculation)
        self._last: Position | None = None
        self._seen_banner = False

    def checkpoint(self) -> bytes:
        return _checkpoint.dump(self)

    @classmethod
    def restore(cls, data: bytes) -> "Parser":
        parser = _checkpoint.load(data)
        if not isinstance(parser, cls):
            raise ValueError("Expected a parser checkpoint")
        return parser

    @property
    def calculation(self) -> Calculation:
        return self._calculation

    def feed(self, line: str | Token) -> Calculation:
        calc = self.calculation
        if calc.end is not None:
            raise ValueError("Cannot feed a finished parser")
        last = self._last
        token = _next_token(line, last)
        if isinstance(token, OrcaBanner):
            if (
                self._seen_banner
                or calc.version is not None
                or calc.children
                or calc.termination.normal is not None
            ):
                raise ValueError(
                    f"Multiple ORCA runs (banner on line {token.start.line}). "
                    "Read each run separately."
                )
            self._seen_banner = True
        if last is None:
            calc.start = token.start
        previous_end = last or token.start
        if (
            type(token) in TERMINATION_MARKERS
            and self._cursor.grammar is CALCULATION_GRAMMAR
        ):
            self._builder.apply(self._cursor.finish(), previous_end)
            self._cursor = Cursor(TERMINATION_GRAMMAR)
        if events := self._cursor.advance(token):
            self._builder.apply(events, previous_end)
        self._last = token.end
        return calc

    def extend(self, lines: Iterable[str | Token]) -> Calculation:
        """Consume a batch without closing the open path when the iterator pauses."""
        for line in lines:
            self.feed(line)
        return self.calculation

    def finish(self) -> Calculation:
        """Close remaining nodes at EOF."""
        calc = self.calculation
        calc.end = self._last or calc.start
        self._builder.apply(self._cursor.finish(), calc.end)
        return calc


def parse(tokens: Iterable[Token]) -> Calculation:
    """Parse a complete token stream."""
    parser = Parser()
    parser.extend(tokens)
    return parser.finish()


def read(source: Source) -> Calculation:
    """Read an output path, open text stream or iterable of lines."""
    return parse(lex(source))
