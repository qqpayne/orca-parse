"""Table-driven predictive parsing of acyclic EBNF over token classes."""

from dataclasses import dataclass
from typing import Literal

from .tokens import Token

type Kind = type[Token]
type Part = Kind | Expr
type Operator = Literal["seq", "choice", "optional", "many"]


@dataclass(frozen=True, slots=True, eq=False)
class Expr:
    """An EBNF declaration. Named productions are also keys for builder enter hooks."""

    op: Operator
    parts: tuple[Part, ...]
    name: str = ""
    greedy: bool = False


def rule(name: str, *parts: Part) -> Expr:
    return Expr("seq", parts, name)


def seq(*parts: Part) -> Expr:
    return Expr("seq", parts)


def _path(part: Part) -> tuple[Part, ...]:
    if isinstance(part, Expr) and part.op == "seq" and not part.name:
        return tuple(item for child in part.parts for item in _path(child))
    return (part,)


def _key(part: Part) -> object:
    # Only anonymous expressions are interchangeable. Named rules emit events
    # and can have different hooks even when their token patterns coincide.
    if isinstance(part, Expr) and not part.name:
        return part.op, part.greedy, tuple(map(_key, part.parts))
    return part


def _factor(paths: list[tuple[Part, ...]]) -> Expr:
    length = 0
    for column in zip(*paths):
        if len(set(map(_key, column))) != 1:
            break
        length += 1

    tails = [seq(*path[length:]) for path in paths]
    if sum(not tail.parts for tail in tails) == 1:
        rest = optional(choice(*(tail for tail in tails if tail.parts)))
    else:
        # Duplicate paths leave multiple empty branches. Grammar rejects them.
        rest = choice(*tails)
    return seq(*paths[0][:length], rest)


def choice(*parts: Part) -> Expr:
    """Factor shared prefixes before building the prediction tables."""
    groups: dict[object, list[Part]] = {}
    for part in parts:
        path = _path(part)
        groups.setdefault(_key(path[0]) if path else None, []).append(part)

    branches: list[Part] = []
    for head, group in groups.items():
        if head is None or len(group) == 1:
            branches.extend(group)
        else:
            branches.append(_factor([_path(part) for part in group]))
    return Expr("choice", tuple(branches))


def optional(part: Part, *, greedy: bool = False) -> Expr:
    return Expr("optional", (part,), greedy=greedy)


def many(part: Part, *, greedy: bool = False) -> Expr:
    return Expr("many", (part,), greedy=greedy)


def one_or_more(part: Part, *, greedy: bool = False) -> Expr:
    return seq(part, many(part, greedy=greedy))


@dataclass(frozen=True, slots=True)
class Enter:
    rule: Expr
    token: Token


@dataclass(frozen=True, slots=True)
class Exit:
    rule: Expr


type Event = Enter | Token | Exit


class Grammar:
    """Compute local expansions, nullability and FOLLOW for a single root."""

    def __init__(self, root: Expr) -> None:
        self.root = root
        self._predict: dict[Part, dict[Kind, tuple[Part, ...]]] = {}
        self._nullable: set[Part] = set()
        self._follow: dict[Part, set[Kind | None]] = {}
        self._analyze(root, root.name)
        self._follow[root].add(None)  # EOF
        # Children precede parents in _predict. Reverse order collects all
        # callers' FOLLOW sets before propagating through a shared expression.
        for part in reversed(self._predict):
            if isinstance(part, Expr):
                self._propagate(part)

    def first(self, part: Part) -> frozenset[Kind]:
        return frozenset(self._predict[part])

    def nullable(self, part: Part) -> bool:
        return part in self._nullable

    def follow(self, part: Part) -> frozenset[Kind | None]:
        return frozenset(self._follow[part])

    def _analyze(self, part: Part, owner: str) -> None:
        if part in self._predict:
            return
        self._follow[part] = set()
        if isinstance(part, type):
            self._predict[part] = {part: ()}
            return
        owner = part.name or owner
        for child in part.parts:
            self._analyze(child, owner)

        count = sum(map(self.nullable, part.parts))
        if part.op == "choice":
            if not part.parts or count > 1:
                raise ValueError(
                    f"{owner}: empty choice or multiple empty alternatives"
                )
            empty = count == 1
        elif part.op == "seq":
            empty = count == len(part.parts)
        else:
            if count:
                raise ValueError(f"{owner}: {part.op} body must consume a token")
            empty = True
        if empty:
            self._nullable.add(part)

        predict: dict[Kind, tuple[Part, ...]] = {}
        for index, child in enumerate(part.parts):
            # Skip only the nullable prefix. A repetition schedules itself
            # after one occurrence of its body.
            expansion = part.parts[index:] if part.op == "seq" else (child,)
            if part.op == "many":
                expansion = (child, part)
            for kind in self._predict[child]:
                if kind in predict and part.op == "choice":
                    raise ValueError(
                        f"{owner}: FIRST/FIRST conflict on {kind.__name__}"
                    )
                predict.setdefault(kind, expansion)
            if part.op == "seq" and not self.nullable(child):
                break
        self._predict[part] = predict

    def _owner(self, expr: Expr) -> str:
        # Walk back to one enclosing production only on a diagnostic path.
        while not expr.name and expr is not self.root:
            expr = next(
                p for p in self._predict if isinstance(p, Expr) and expr in p.parts
            )
        return expr.name or expr.op

    def _propagate(self, expr: Expr) -> None:
        follow = self._follow[expr].copy()
        if self.nullable(expr) and expr.op != "seq" and not expr.greedy:
            overlap = self.first(expr).intersection(follow)
            if overlap:
                names = ", ".join(sorted(kind.__name__ for kind in overlap))
                raise ValueError(
                    f"{self._owner(expr)}: FIRST/FOLLOW conflict on {names} ({expr.op})"
                )
        if expr.op == "many":
            follow.update(self._predict[expr])
        for child in reversed(expr.parts):
            self._follow[child].update(follow)
            if expr.op == "seq":
                if not self.nullable(child):
                    follow.clear()
                follow.update(self._predict[child])


class Cursor:
    """A stack of pending grammar symbols and exits for one input stream."""

    def __init__(self, grammar: Grammar) -> None:
        self.grammar = grammar
        self._stack: list[Part | Exit] = [grammar.root]

    def advance(self, token: Token) -> tuple[Event, ...]:
        kind = type(token)
        predict = self.grammar._predict
        if kind not in predict:
            return ()

        # Probe without changing the stack. An unrelated line must leave
        # all pending options and open productions available.
        events: list[Event] = []
        for index in reversed(range(len(self._stack))):
            part = self._stack[index]
            if isinstance(part, Exit):
                events.append(part)
            elif kind in predict[part]:
                break
            elif not self.grammar.nullable(part):
                return ()
        else:
            return ()

        del self._stack[index:]
        while isinstance(part, Expr):
            if part.name:
                events.append(Enter(part, token))
                self._stack.append(Exit(part))
            expansion = predict[part][kind]
            self._stack.extend(reversed(expansion[1:]))
            part = expansion[0]

        events.append(token)
        while self._stack and isinstance(self._stack[-1], Exit):
            events.append(self._stack[-1])
            self._stack.pop()
        return tuple(events)

    def finish(self) -> tuple[Exit, ...]:
        exits = tuple(p for p in reversed(self._stack) if isinstance(p, Exit))
        self._stack.clear()
        return exits
