"""One named capture per token field, decoded at the lexical boundary."""

import re
from collections.abc import Callable
from dataclasses import fields

from .source import Span
from .tokens import Token

type Decoder = Callable[[str], object]


class Rule:
    def __init__(self, token: type[Token], pattern: str, **decoders: Decoder) -> None:
        self.token = token
        self.pattern = re.compile(pattern)
        self.decoders = decoders

        # Reject misspelled fields and unnamed captures before reading any log.
        payload = {
            f.name: f.type for f in fields(token) if f.name not in _SOURCE_FIELDS
        }
        groups = self.pattern.groupindex.keys()
        if groups != payload.keys() or self.pattern.groups != len(groups):
            raise ValueError(f"Capture groups do not match {token.__name__}")
        required = {name for name, typ in payload.items() if typ is not str}
        if not required <= decoders.keys() <= groups:
            raise ValueError(f"Invalid field decoders for {token.__name__}")

    def decode(self, match: re.Match[str], text: str, span: Span) -> Token:
        data: dict[str, object] = match.groupdict("")
        for name, decoder in self.decoders.items():
            data[name] = decoder(match[name] or "")
        constructor: Callable[..., Token] = self.token
        return constructor(text, span.start, span.end, **data)


_SOURCE_FIELDS = {f.name for f in fields(Token)}
