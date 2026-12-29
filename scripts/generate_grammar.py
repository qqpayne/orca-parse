"""Print the grammar used by the incremental parser."""

import re
from collections import deque

from orca_parse.calculations.grammar import CALCULATION_GRAMMAR, TERMINATION_GRAMMAR
from orca_parse.core.syntax import Expr, Part, seq
from orca_parse.core.tokens import Token


def terminal_name(cls: type[Token]) -> str:
    """Derive the EBNF spelling from the token class, preserving acronyms."""
    name = cls.__name__.removesuffix("Token")
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", name).lower()


def ebnf(*roots: Expr) -> str:
    """Render named productions once, in order of discovery."""
    rules = {root.name: root for root in roots}
    queue = deque(roots)

    def render(part: Part, nested: bool = False) -> str:
        if isinstance(part, type):
            return f'"{terminal_name(part)}"'
        if part.name:
            if part.name not in rules:
                rules[part.name] = part
                queue.append(part)
            elif rules[part.name] is not part:
                raise ValueError(f"Duplicate production: {part.name}")
            return part.name
        if part.op == "optional":
            return f"[ {render(part.parts[0])} ]"
        if part.op == "many":
            return f"{{ {render(part.parts[0])} }}"
        if part.op == "choice":
            body = " | ".join(render(p) for p in part.parts)
            return f"( {body} )" if nested else body
        return ", ".join(render(p, len(part.parts) > 1) for p in part.parts)

    lines: list[str] = []
    while queue:
        item = queue.popleft()
        body = render(seq(*item.parts))
        line = f"{item.name} = {body} ;"
        if len(line) > 96:
            line = f"{item.name} ="
            while len(body) > 88:
                split = max(body.rfind(", ", 0, 88), body.rfind("| ", 0, 88))
                if split < 0:
                    break
                line += f"\n    {body[: split + 1]}"
                body = body[split + 2 :]
            line += f"\n    {body} ;"
        lines.append(line)
    return "\n\n".join(lines)


if __name__ == "__main__":
    print(ebnf(CALCULATION_GRAMMAR.root, TERMINATION_GRAMMAR.root))
