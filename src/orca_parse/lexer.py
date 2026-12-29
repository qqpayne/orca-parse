"""Line-oriented tokens. Interpretation of rows belongs to the parser."""

import re
from collections.abc import Iterator

from .calculations.lexicon import LEXICAL_RULES
from .core.source import NUMBER, Position, Source, Span, locate, located_lines, number
from .core.tokens import Blank, Numbers, Text, Token

__all__ = ["lex", "tokenize"]

_NUMBERS = re.compile(rf"{NUMBER}(?:\s+{NUMBER})+")


def _classify(text: str, span: Span) -> Token:
    content = text.strip()
    if not content:
        return Blank(text, span.start, span.end)
    for rule in LEXICAL_RULES.values():
        if match := rule.pattern.fullmatch(content):
            return rule.decode(match, text, span)
    if _NUMBERS.fullmatch(content):
        numbers = tuple(
            int(field) if field.lstrip("+-").isdecimal() else number(field)
            for field in content.split()
        )
        return Numbers(
            text,
            span.start,
            span.end,
            numbers,
            leading_sign=content.startswith(("+", "-")),
        )
    return Text(text, span.start, span.end)


def tokenize(line: str, start: Position) -> Token:
    return _classify(*locate(line, start))


def lex(source: Source) -> Iterator[Token]:
    """Yield one token per input line, preserving unrecognised lines as text."""
    for text, span in located_lines(source):
        yield _classify(text, span)
