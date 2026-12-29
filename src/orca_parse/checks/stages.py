"""Plan matching and checks for the observed top-level stages."""

from collections.abc import Iterator

from ..calculations.evaluation.checks import evaluation_results
from ..calculations.evaluation.model import Evaluation
from ..calculations.irc.checks import irc_directions
from ..calculations.irc.model import IRC
from ..calculations.model import Calculation
from ..calculations.optimization.model import Optimization, OptimizationRole
from ..calculations.scan.checks import scan_completeness, scan_selection
from ..calculations.scan.model import Scan
from ..calculations.vibrations.checks import frequency_results
from ..calculations.vibrations.model import Frequencies
from ..core.plan import CalculationPlan, PlannedStage
from ..core.report import CheckResult, Evidence
from ..core.source import Span
from ..core.tree import Node


def _matches(node: Node, stage: PlannedStage) -> bool:
    if not isinstance(node, stage.node_type):
        return False
    if stage.method and getattr(node, "method", None) != stage.method:
        return False
    return getattr(node, "role", None) == stage.role


def expected(
    calc: Calculation, plan: CalculationPlan, ended: bool
) -> Iterator[CheckResult]:
    observed: list[int] = []
    for stage in plan.stages:
        label = stage.role or stage.method or stage.kind
        for i, node in enumerate(calc.children):
            if i not in observed and _matches(node, stage):
                observed.append(i)
                yield CheckResult(
                    "stage.present",
                    True,
                    f"Observed {label}",
                    node.id,
                    (Evidence(label, Span(node.start, node.start)),),
                )
                break
        else:
            yield CheckResult(
                "stage.present", False if ended else None, f"Expected {label}"
            )
    if len(plan.stages) > 1:
        ordered: bool | None = observed == sorted(observed)
        if ordered and len(observed) != len(plan.stages):
            ordered = None
        yield CheckResult(
            "stage.order",
            ordered,
            "Order of planned stages",
            calc.id,
            tuple(
                Evidence(
                    calc.children[i].id,
                    Span(calc.children[i].start, calc.children[i].start),
                )
                for i in observed
            ),
        )


def observed(
    calc: Calculation, plan: CalculationPlan | None, ended: bool
) -> Iterator[CheckResult]:
    previous: Node | None = None
    for node in calc.children:
        if isinstance(node, Evaluation):
            yield from evaluation_results(node, ended)
        elif isinstance(node, Frequencies):
            expected = plan.imaginary_modes if plan else None
            if (
                plan is None
                and isinstance(previous, Optimization)
                and previous.role == OptimizationRole.TRANSITION_STATE
            ):
                expected = 1
            yield from frequency_results(node, ended, expected)
        elif isinstance(node, Scan):
            yield scan_completeness(node, plan, ended)
        elif isinstance(node, IRC) and plan and plan.directions:
            yield irc_directions(node, plan, ended)
        previous = node
    if (
        plan and any(s.role == OptimizationRole.REFINEMENT for s in plan.stages)
    ) or any(
        opt.role == OptimizationRole.REFINEMENT
        for opt in calc.children_of(Optimization)
    ):
        yield scan_selection(calc, ended)
