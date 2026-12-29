"""The observed tree and termination of an ORCA run."""

from collections.abc import Iterator
from dataclasses import dataclass, field

from ..core.source import Position, Span
from ..core.tree import Node
from .irc.model import IRCBranch


@dataclass(slots=True)
class Termination:
    normal: bool | None = None
    error_module: str | None = None
    message: str | None = None
    source: Span | None = None


@dataclass(slots=True, kw_only=True)
class Calculation(Node):
    id: str = "Calculation:1"
    parent_id: None = None
    start: Position = field(default_factory=lambda: Position(1, 0))
    version: str | None = None
    termination: Termination = field(default_factory=Termination)

    def __str__(self) -> str:
        """Render the calculation tree in output order."""

        def lines(node: Node, indent: str) -> Iterator[str]:
            label = type(node).__name__
            number = getattr(node, "number", None)
            if number is not None:
                label += f" {number}"
            detail = (
                node.direction
                if isinstance(node, IRCBranch)
                else getattr(node, "role", None)
            )
            if detail is not None:
                label += f" ({detail})"
            yield indent + label
            for child in node.children:
                yield from lines(child, indent + "  ")

        return "\n".join(lines(self, ""))

    def find_all[T: Node](self, cls: type[T]) -> list[T]:
        return [node for node in self.walk() if isinstance(node, cls)]
