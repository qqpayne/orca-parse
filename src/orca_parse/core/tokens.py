"""Source-backed ORCA lines and fallback tokens."""

from dataclasses import dataclass

from .source import Position, Span


@dataclass(frozen=True, slots=True)
class Token:
    text: str
    start: Position
    end: Position

    @property
    def span(self) -> Span:
        return Span(self.start, self.end)


@dataclass(frozen=True, slots=True)
class Numbers(Token):
    numbers: tuple[int | float, ...]
    leading_sign: bool = False

    @property
    def index(self) -> int | None:
        """Only an unsigned integer can start an indexed table row."""
        if self.leading_sign or not self.numbers:
            return None
        first = self.numbers[0]
        return first if isinstance(first, int) and first >= 0 else None


@dataclass(frozen=True, slots=True)
class Blank(Token):
    pass


@dataclass(frozen=True, slots=True)
class Text(Token):
    pass
