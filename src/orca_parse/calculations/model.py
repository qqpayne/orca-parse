"""The observed tree and termination of an ORCA run."""

from dataclasses import dataclass, field
from typing import override

from ..core.source import Position, Span
from ..core.tree import Node, NodeDetails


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

    @override
    def _tree_parameters(self) -> NodeDetails:
        return {"version": self.version, "normal": self.termination.normal}

    def find_all[T: Node](self, cls: type[T]) -> list[T]:
        return [node for node in self.walk() if isinstance(node, cls)]
