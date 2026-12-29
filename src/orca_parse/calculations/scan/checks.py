"""Completeness of scans and ScanTS point selection."""

from ...core.plan import CalculationPlan
from ...core.report import CheckResult, Evidence
from .model import Scan, ScanTS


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
        tuple(
            Evidence(key, source)
            for key, source in scan.sources.items()
            if key != "selected_point_number"
        ),
    )


def scan_selection(scan: ScanTS | None, ended: bool) -> CheckResult:
    ts = scan.ts_optimization if scan else None
    if scan is None or scan.selected_point_number is None or ts is None:
        return CheckResult(
            "scants.selection",
            False if ended else None,
            "No ScanTS point selection observed",
            ts.id if ts else None,
        )
    source = scan.sources.get("selected_point_number")
    return CheckResult(
        "scants.selection",
        scan.selected_point is not None,
        f"ScanTS selected point {scan.selected_point_number}",
        ts.id,
        (Evidence(scan.selected_point_number, source),),
    )
