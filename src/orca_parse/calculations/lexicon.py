"""Recognize run markers and compose the slice lexicons in first-match order."""

from ..core.lexicon import Rule
from ..core.tokens import Blank, Numbers, Text, Token
from .evaluation.lexicon import RULES as EVALUATION_RULES
from .irc.lexicon import RULES as IRC_RULES
from .neb.lexicon import RULES as NEB_RULES
from .optimization.lexicon import RULES as OPTIMIZATION_RULES
from .scan.lexicon import RULES as SCAN_RULES
from .tokens import (
    ErrorTermination,
    ModuleError,
    NormalTermination,
    OrcaBanner,
    OrcaVersion,
)
from .vibrations.lexicon import RULES as VIBRATIONS_RULES

GENERAL_RULES = (
    Rule(OrcaBanner, r"\*\s+O\s+R\s+C\s+A\s+\*"),
    Rule(OrcaVersion, r"Program Version\s+(?P<version>[\d.]+).*"),
    Rule(NormalTermination, r"\**\s*ORCA TERMINATED NORMALLY\s*\**"),
    Rule(
        ErrorTermination, r"ORCA finished by error termination in\s+(?P<module>\S+).*"
    ),
    Rule(
        ModuleError,
        r"\[file [^]]+\]:\s*Error \((?P<module>[^)]+)\):\s*(?P<message>.*)",
    ),
)

# Preserve priority both between sections and within each section.
_SECTIONS = (
    GENERAL_RULES,
    IRC_RULES,
    NEB_RULES,
    SCAN_RULES,
    EVALUATION_RULES,
    OPTIMIZATION_RULES,
    VIBRATIONS_RULES,
)
LEXICAL_RULES: dict[type[Token], Rule] = {}
for section in _SECTIONS:
    for pattern in section:
        if pattern.token in LEXICAL_RULES or pattern.token in (
            Blank,
            Numbers,
            Text,
        ):
            raise ValueError(f"Duplicate token class: {pattern.token.__name__}")
        LEXICAL_RULES[pattern.token] = pattern
