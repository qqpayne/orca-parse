"""Build a tree from balanced production events."""

from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, cast

from .source import Position
from .syntax import Enter, Event, Exit, Expr
from .tokens import Token
from .tree import Node

# Parser.checkpoint() pickles each Scope and its consumer. Avoid closures:
# bind module-level functions with functools.partial or use a callable
# module-level dataclass for mutable state. Bound values must be pickleable too.
type TokenConsumer = Callable[[Token], None]
type EnterHook = Callable[[Scope, Token], TokenConsumer | None]


def specialize[N: Node](node: Node, cls: type[N]) -> N:
    """Narrow a live node in place. The subclass must have a compatible layout.

    This skips __init__. New fields need class defaults or explicit initialization.
    """
    if type(node) is not cls:
        if not issubclass(cls, type(node)):
            raise TypeError(f"Cannot specialize {type(node).__name__} to {cls.__name__}")
        node.__class__ = cls
    return cast(N, node)


@dataclass(slots=True)
class Scope:
    """One bound production. A transparent rule shares its parent's node."""

    node: Node
    consume: TokenConsumer
    _counts: Counter[str] = field(default_factory=Counter)
    on_exit: TokenConsumer | None = None

    def open[N: Node](self, cls: type[N], token: Token, **fields: Any) -> N:
        parent = self.node
        name = cls._id_kind or cls.__name__
        self._counts[name] += 1
        child = cls(
            id=f"{parent.id}/{name}:{self._counts[name]}",
            parent_id=parent.id,
            start=token.start,
            **fields,
        )
        parent.children.append(child)
        self.node = child
        self._counts = Counter()
        return child


class Builder:
    def __init__(
        self, root: Node, consume: TokenConsumer, enter_hooks: Mapping[Expr, EnterHook]
    ):
        self._enter_hooks = enter_hooks
        self._stack = [Scope(root, consume)]

    def apply(self, events: tuple[Event, ...], end: Position) -> None:
        for event in events:
            current = self._stack[-1]
            if isinstance(event, Enter):
                if hook := self._enter_hooks.get(event.rule):
                    scope = Scope(current.node, current.consume, current._counts)
                    scope.consume = hook(scope, event.token) or current.consume
                    self._stack.append(scope)
            elif isinstance(event, Exit):
                if event.rule in self._enter_hooks:
                    self._stack.pop()
                    if current.node is not self._stack[-1].node: # closing node vs parent node
                        current.node.end = end
                    if current.on_exit is not None:
                        boundary_token = next(
                            (item for item in events if isinstance(item, Token)), None
                        )
                        if boundary_token is not None:
                            current.on_exit(boundary_token)
            else:
                current.consume(event)
                end = event.end
