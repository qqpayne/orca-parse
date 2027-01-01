"""Expected IRC stage and branch directions."""

import re

from ...core.plan import PlannedStage
from .model import IRC, IRCDirection


def _directions(settings: str) -> tuple[IRCDirection, ...]:
    match = re.search(r"\bdirection\s+(\w+)", settings)
    if not match or match[1] == "both":
        return IRCDirection.FORWARD, IRCDirection.BACKWARD
    value = "downhill" if match[1] == "down" else match[1]
    return tuple(direction for direction in IRCDirection if direction == value)


def stages(
    keywords: set[str], settings: str
) -> tuple[tuple[PlannedStage, ...], tuple[IRCDirection, ...]]:
    if not keywords & {"irc", "looseirc", "normalirc", "tightirc", "verytightirc"}:
        return (), ()
    return (PlannedStage(IRC),), _directions(settings)
