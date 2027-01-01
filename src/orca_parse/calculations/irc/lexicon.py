"""Line patterns for IRC branches and iteration tables."""

import re

from ...core.lexicon import Rule
from . import tokens as T


def _labels(text: str) -> tuple[str, ...]:
    return tuple(" ".join(label.split()) for label in re.findall(r"\w+\([^)]*\)", text))


_HEADER = r"Iteration\s+E\(Eh\)\s+dE\(kcal/mol\)\s+max\(\|G\|\)\s+RMS\(G\)"


RULES = (
    Rule(T.IRC, r"Intrinsic Reaction Coordinate Calculation"),
    Rule(
        T.IRCBranch,
        r"\*+\s*(?P<direction>FORWARD|BACKWARD|DOWNHILL) IRC\s*\*+",
        direction=str.lower,
    ),
    Rule(
        T.IRCHeaderV7,
        rf"{_HEADER}\s+max\(\|S\|\)\s+RMS\(S\)\s+(?:MW-)?Displ\.(?P<coordinate_labels>.*)",
        coordinate_labels=_labels,
    ),
    Rule(
        T.IRCHeaderV6,
        rf"{_HEADER}(?P<coordinate_labels>.*)",
        coordinate_labels=_labels,
    ),
    Rule(T.IRCSuccess, r"\*+\s*THE IRC HAS CONVERGED\s*\*+"),
    Rule(
        T.IRCLimit,
        r"\*+\s*MAXIMUM NUMBER OF ITERATIONS REACHED - STOPPING IRC RUN\s*\*+",
    ),
    Rule(T.IRCSummary, r"IRC PATH SUMMARY"),
)
