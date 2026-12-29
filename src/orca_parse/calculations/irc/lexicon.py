"""Line patterns for IRC branches and iteration tables."""

import re

from ...core.lexicon import Rule
from . import tokens as T


def _labels(text: str) -> tuple[str, ...]:
    return tuple(" ".join(label.split()) for label in re.findall(r"\w+\([^)]*\)", text))


RULES = (
    Rule(T.IRC, r"Intrinsic Reaction Coordinate Calculation"),
    Rule(
        T.IRCBranch,
        r"\*+\s*(?P<direction>FORWARD|BACKWARD|DOWNHILL) IRC\s*\*+",
        direction=str.lower,
    ),
    Rule(
        T.IRCHeader,
        r"Iteration\s+E\(Eh\)\s+dE\(kcal/mol\)\s+max\(\|G\|\)\s+RMS\(G\)(?P<coordinate_labels>.*)",
        coordinate_labels=_labels,
    ),
    Rule(T.IRCSuccess, r"\*+\s*THE IRC HAS CONVERGED\s*\*+"),
    Rule(
        T.IRCLimit,
        r"\*+\s*MAXIMUM NUMBER OF ITERATIONS REACHED - STOPPING IRC RUN\s*\*+",
    ),
    Rule(T.IRCSummary, r"IRC PATH SUMMARY"),
)
