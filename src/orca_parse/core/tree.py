"""Base nodes, traversal and lifetimes for the calculation tree."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from textwrap import indent
from typing import ClassVar

from .source import Position, Span

type NodeDetails = dict[str, str | int | float | bool | None]


@dataclass(slots=True, kw_only=True)
class Node:
    """Base class for all nodes in the calculation tree.

    Subclasses add calculation-specific data and inherit traversal and formatting.
    Override `_tree_label()` to define a label and `_tree_parameters()` to add details.
    """

    _id_kind: ClassVar[str | None] = None
    id: str
    parent_id: str | None
    start: Position
    end: Position | None = None
    children: list[Node] = field(default_factory=list, repr=False)
    sources: dict[str, Span] = field(default_factory=dict, repr=False)

    def __str__(self) -> str:
        return self.format_tree()

    def format_tree(self, *, details: bool = True) -> str:
        """Render this subtree in output order, including parameters by default."""
        label = self._tree_label()
        if details:
            parameters = ", ".join(
                f"{name}={value}"
                for name, value in self._tree_parameters().items()
                if value is not None
            )
            if parameters:
                label += f" [{parameters}]"
        lines = [label]
        for child in self.children:
            lines.append(indent(child.format_tree(details=details), "  "))
        return "\n".join(lines)

    def _tree_label(self) -> str:
        """Return the label for this node, which defaults to its class name."""
        return type(self).__name__

    def _tree_parameters(self) -> NodeDetails:
        """Return optional label parameters. Values of `None` are omitted."""
        return {}

    def walk(self) -> Iterator[Node]:
        """Visit this subtree in output order, including its root."""
        yield self
        for child in self.children:
            yield from child.walk()

    def children_of[T: Node](self, cls: type[T]) -> list[T]:
        return [child for child in self.children if isinstance(child, cls)]
