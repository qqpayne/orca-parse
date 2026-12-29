"""Completeness of scans and ScanTS point selection."""

from ...core.plan import CalculationPlan
from ...core.report import CheckResult, Evidence
from ..model import Calculation
from ..optimization.model import Optimization, OptimizationRole
from .model import Scan


def scan_completeness(
    scan: Scan, plan: CalculationPlan | None, ended: bool
) -> CheckResult:
    requested = plan.scan_points if plan else None
    target = requested if requested is not None else scan.expected_points
    points = scan.points
    actual = len(points)
    verdict: bool | None = None
    if target is not None and (ended or scan.done):
        count_matches = actual == target or (
            scan.passed_maximum and scan.done and actual < target
        )
        verdict = (
            actual > 0
            and bool(scan.axes)
            and scan.expected_axes in (None, len(scan.axes))
            and count_matches
            and scan.expected_points in (None, target)
            and all(
                p.number == i
                and p.energy is not None
                and len(p.coordinates) == len(scan.axes)
                and None not in p.coordinates
                for i, p in enumerate(points, 1)
            )
        )
    return CheckResult(
        "scan.complete",
        verdict,
        f"Observed {actual} of {target} scan points",
        scan.id,
        tuple(Evidence(key, source) for key, source in scan.sources.items()),
    )


def scan_selection(calc: Calculation, ended: bool) -> CheckResult:
    ts = next(
        (
            n
            for n in calc.children
            if isinstance(n, Optimization)
            and n.role == OptimizationRole.TRANSITION_STATE
        ),
        None,
    )
    if ts is None or ts.selected_point_number is None:
        return CheckResult(
            "scants.selection",
            False if ended else None,
            "No ScanTS point selection observed",
            ts.id if ts else None,
        )
    return CheckResult(
        "scants.selection",
        ts.selected_point_id is not None,
        f"ScanTS selected point {ts.selected_point_number}",
        ts.id,
        (Evidence(ts.selected_point_number, ts.sources.get("selected_point")),),
    )
