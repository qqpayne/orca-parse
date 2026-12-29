"""Source positions and numeric notation shared by the readers."""

import os
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

type Source = str | os.PathLike[str] | Iterable[str]


@dataclass(frozen=True, slots=True)
class Position:
    """One-based line and zero-based character offset in the original stream."""

    line: int
    offset: int
    source: str | None = None


@dataclass(frozen=True, slots=True)
class Span:
    start: Position
    end: Position


def source_lines(source: Source) -> Iterator[str]:
    if isinstance(source, (str, os.PathLike)):
        with open(source, encoding="utf-8", errors="replace", newline="") as stream:
            yield from stream
    else:
        yield from source


def locate(line: str, start: Position) -> tuple[str, Span]:
    """Exclude the line ending from the text while counting it in the span."""
    end = Position(start.line, start.offset + len(line), start.source)
    return line.rstrip("\r\n"), Span(start, end)


def located_lines(source: Source) -> Iterator[tuple[str, Span]]:
    name = os.fspath(source) if isinstance(source, (str, os.PathLike)) else None
    offset = 0
    for line_no, line in enumerate(source_lines(source), start=1):
        text, span = locate(line, Position(line_no, offset, name))
        yield text, span
        offset = span.end.offset


# ORCA also prints Fortran exponents in some tables.
NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eEdD][+-]?\d+)?"


def number(text: str) -> float:
    return float(text.replace("D", "E").replace("d", "e"))
