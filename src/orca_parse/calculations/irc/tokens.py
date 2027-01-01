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
class IRCHeaderV6(Token):
    coordinate_labels: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class IRCHeaderV7(Token):
    """Iteration header with three displacement columns before the coordinates that is present only in ORCA after version 7."""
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
