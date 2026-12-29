"""ORCA and process termination, and convergence throughout the tree."""

from collections.abc import Iterator

from ..core.report import CheckResult, Evidence
from .evaluation.model import SCF
from .irc.model import IRCBranch
from .model import Calculation
from .neb.model import NEB
from .optimization.model import Optimization


def termination(calc: Calculation) -> Iterator[CheckResult]:
    outcome = calc.termination
    if outcome.normal is None:
        message = "ORCA termination has not been observed"
    elif outcome.normal:
        message = "ORCA terminated normally"
    else:
        message = f"ORCA error in {outcome.error_module}"
    yield CheckResult(
        "orca.termination",
        outcome.normal,
        message,
        calc.id,
        (Evidence(outcome.error_module or outcome.normal, outcome.source),)
        if outcome.source
        else (),
    )


def _convergence(node: SCF | Optimization | NEB | IRCBranch) -> CheckResult:
    if isinstance(node, IRCBranch):
        kind = "irc"
        label = f"IRC {node.direction}"
    elif isinstance(node, Optimization):
        kind = "optimization"
        label = "Optimization"
    else:
        label = type(node).__name__
        kind = label.lower()
    source = node.sources.get("converged")
    return CheckResult(
        f"{kind}.convergence",
        node.converged,
        f"{label} convergence",
        node.id,
        (Evidence(node.converged, source),) if source else (),
    )


def convergence(calc: Calculation) -> Iterator[CheckResult]:
    for node in calc.walk():
        if isinstance(node, (SCF, Optimization, NEB, IRCBranch)):
            yield _convergence(node)
