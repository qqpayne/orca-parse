"""Base nodes, traversal and lifetimes for the calculation tree."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field

from .source import Position, Span


@dataclass(slots=True, kw_only=True)
class Node:
    id: str
    parent_id: str | None
    start: Position
    end: Position | None = None
    children: list[Node] = field(default_factory=list, repr=False)
    sources: dict[str, Span] = field(default_factory=dict, repr=False)

    def walk(self) -> Iterator[Node]:
        """Visit this subtree in output order, including its root."""
        yield self
        for child in self.children:
            yield from child.walk()

    def children_of[T: Node](self, cls: type[T]) -> list[T]:
        return [child for child in self.children if isinstance(child, cls)]
