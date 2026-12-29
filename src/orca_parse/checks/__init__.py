"""Read-only checks. Absence of a conclusion never implies convergence."""

from collections.abc import Iterable

from ..calculations import checks as calc_checks
from ..calculations.model import Calculation
from ..core.plan import CalculationPlan
from ..core.report import Check, Report
from . import stages

__all__ = ["check"]


def check(
    calc: Calculation,
    plan: CalculationPlan | None = None,
    *,
    checks: Iterable[Check[Calculation]] = (),
) -> Report:
    """Assess the observations available at this instant, without closing the parser."""
    ended = calc.termination.normal is not None
    results = list(calc_checks.termination(calc))
    if plan is not None:
        results.extend(stages.expected(calc, plan, ended))
    results.extend(calc_checks.convergence(calc))
    results.extend(stages.observed(calc, plan, ended))
    for custom in checks:
        results.extend(custom(calc))
    return Report(tuple(results))
