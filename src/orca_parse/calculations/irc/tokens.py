"""IRC tokens."""

from dataclasses import dataclass

from ...core.tokens import Token


@dataclass(frozen=True, slots=True)
class IRC(Token):
    pass


@dataclass(frozen=True, slots=True)
class IRCBranch(Token):
    direction: str


@dataclass(frozen=True, slots=True)
class IRCHeader(Token):
    coordinate_labels: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class IRCSuccess(Token):
    pass


@dataclass(frozen=True, slots=True)
class IRCLimit(Token):
    pass


@dataclass(frozen=True, slots=True)
class IRCSummary(Token):
    pass
