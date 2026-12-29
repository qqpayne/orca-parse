"""Check that the observed IRC includes the requested branches."""

from ...core.plan import CalculationPlan
from ...core.report import CheckResult, Evidence
from ...core.source import Span
from .model import IRC


def irc_directions(irc: IRC, plan: CalculationPlan, ended: bool) -> CheckResult:
    observed = [branch.direction for branch in irc.branches]
    verdict: bool | None = sorted(observed) == sorted(plan.directions)
    if not ended and not verdict and set(observed) < set(plan.directions):
        verdict = None
    return CheckResult(
        "irc.directions",
        verdict,
        f"Expected IRC directions {', '.join(plan.directions)}",
        irc.id,
        tuple(Evidence(b.direction, Span(b.start, b.start)) for b in irc.branches),
    )
