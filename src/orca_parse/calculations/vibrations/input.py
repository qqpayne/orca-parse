"""Expected frequency analysis and thermochemistry temperatures."""

import re

from ...core.plan import PlannedStage
from ...core.source import NUMBER, number
from .model import Frequencies


def stages(
    keywords: set[str], settings: str
) -> tuple[tuple[PlannedStage, ...], tuple[float, ...]]:
    if not keywords & {"freq", "anfreq", "numfreq"}:
        return (), ()
    method = "numfreq" if "numfreq" in keywords else "freq"
    temp = re.search(rf"\btemp\s+({NUMBER}(?:\s*,\s*{NUMBER})*)", settings)
    temperatures = tuple(map(number, temp[1].split(","))) if temp else ()
    return (PlannedStage(Frequencies, method),), temperatures
