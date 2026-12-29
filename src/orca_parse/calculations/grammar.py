"""Top-level output grammar for one ORCA run."""

from ..core.syntax import Grammar, choice, many, one_or_more, optional, rule, seq
from .evaluation import grammar as evaluation
from .irc import grammar as irc
from .neb import grammar as neb
from .optimization import grammar as optimization
from .scan import grammar as scan
from .tokens import ErrorTermination, ModuleError, NormalTermination, OrcaVersion
from .vibrations import grammar as vibrations

_stage = rule(
    "Stage",
    choice(
        evaluation.single,
        evaluation.engrad,
        evaluation.bare,
        optimization.optimization,
        vibrations.frequencies,
        scan.rigid,
        scan.relaxed,
        neb.neb,
        irc.irc,
    ),
)
CALCULATION_GRAMMAR = Grammar(rule("Calculation", optional(OrcaVersion), many(_stage)))

# A termination marker can follow any prefix of the calculation.
TERMINATION_GRAMMAR = Grammar(
    rule(
        "Termination",
        choice(
            NormalTermination,
            ErrorTermination,
            seq(one_or_more(ModuleError), optional(ErrorTermination)),
        ),
    )
)
TERMINATION_MARKERS = TERMINATION_GRAMMAR.first(TERMINATION_GRAMMAR.root)
