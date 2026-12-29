"""Check the final-cycle criteria of geometry optimizations."""

from collections.abc import Iterator

from ...core.report import CheckResult, Evidence
from ..model import Calculation
from .model import Optimization


def all_criteria(calc: Calculation) -> Iterator[CheckResult]:
    """Optionally require all five ORCA criteria in each optimization's last cycle."""
    for opt in calc.find_all(Optimization):
        cycles = opt.cycles
        criteria = cycles[-1].criteria if cycles else {}
        passed = None
        if opt.converged is not None and len(criteria) == 5:
            passed = all(criterion.converged for criterion in criteria.values())
        yield CheckResult(
            "optimization.criteria",
            passed,
            "All five final-cycle criteria",
            opt.id,
            tuple(Evidence(c.converged, c.source) for c in criteria.values()),
        )
