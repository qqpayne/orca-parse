from itertools import product
from math import dist

import pytest

from orca_parse import Parser, check, read
from orca_parse.core.geometry import InternalCoordinate, Parameter
from orca_parse.nodes import (
    Optimization,
    RelaxedScan,
    RelaxedScanPoint,
    RigidScan,
    RigidScanPoint,
    ScanTS,
    TSOptimization,
    TSRefinement,
)


def test_relaxed_points_are_optimizations_and_profile_final_energies(logs):
    calc = read(logs / "relaxed-scan.out")
    (scan,) = calc.children
    assert type(scan) is RelaxedScan
    assert not hasattr(scan, "refinement")
    (axis,) = scan.axes
    assert axis.coordinate == InternalCoordinate("bond", (1, 0))
    assert axis.coordinate.unit == "angstrom"
    assert (axis.start, axis.end, axis.steps) == (0.95, 1.05, 3)
    assert scan.done and scan.expected_points == 3
    assert calc.find_all(Optimization) == scan.points
    assert all(isinstance(p, RelaxedScanPoint) for p in scan.points)
    assert [len(p.cycles) for p in scan.points] == [4, 3, 3]
    assert all(p.converged for p in scan.points)
    assert [r.node_id for r in check(calc).by_code("optimization.convergence")] == [
        p.id for p in scan.points
    ]
    (target,) = scan.points[1].fixed_coordinates
    assert target.coordinate == axis.coordinate and target.value == 1.0
    assert scan.points[1].values == (target,)
    profile = scan.profile()
    assert profile.numbers == (1, 2, 3)
    assert profile.coordinates == ((0.95,), (1.0,), (1.05,))
    assert profile.energies == (-74.963967843687, -74.965774051713, -74.962098865437)


@pytest.mark.parametrize(
    "name, kinds, expected",
    [
        ("relaxed-scan-angles", ("angle", "dihedral"), ((98, -110), (103, -100))),
        ("relaxed-scan-simultaneous", ("bond", "bond"), ((0.97, 1.02), (1.03, 0.98))),
        (
            "relaxed-scan-grid",
            ("bond", "bond"),
            ((0.97, 1.02), (0.97, 0.98), (1.03, 1.02), (1.03, 0.98)),
        ),
    ],
)
def test_relaxed_axes_and_observed_coordinates(logs, name, kinds, expected):
    (scan,) = read(logs / f"{name}.out").children
    assert tuple(a.coordinate.kind for a in scan.axes) == kinds
    assert scan.expected_points == len(expected)
    assert scan.profile().coordinates == expected
    for point in scan.points:
        assert point.converged
        assert point.energy == point.final_evaluation.energy
        assert point.energy is not None


def test_point_is_live_before_settings_and_keeps_axis_order_across_resume():
    parser = Parser()
    calc = parser.extend(
        [
            "*** Relaxed Surface Scan ***",
            "Bond (1, 0): range=0.97..1.03 steps=2",
            "Bond (2, 0): range=1.02..0.98 steps=2",
            "*** RELAXED SURFACE SCAN STEP 1 ***",
        ]
    )
    (scan,) = calc.children
    (point,) = scan.points
    assert isinstance(point, RelaxedScanPoint)
    assert point.start.line == 4 and point.values == (None, None)
    parser.feed("*** Bond (2, 0): 1.02 ***")
    assert point.coordinates == (None, 1.02)
    assert point.values[1].source.start.line == 5
    assert point.energy is None and not point.cycles

    resumed = Parser.restore(parser.checkpoint())
    resumed.feed("*** Bond (1, 0): 0.97 ***")
    resumed.feed("Geometry optimization settings:")
    resumed.feed("*** GEOMETRY OPTIMIZATION CYCLE 1 ***")
    (continued,) = resumed.calculation.find_all(RelaxedScanPoint)
    assert continued.coordinates == (0.97, 1.02)
    assert [v.source.start.line for v in continued.values] == [6, 5]
    assert continued.cycles[0].parent_id == continued.id


def test_failed_scan_does_not_fabricate_a_point_energy(logs):
    calc = read(logs / "relaxed-scan-maxiter.out")
    (scan,) = calc.children
    assert not scan.done
    assert scan.expected_points == 3
    assert scan.profile().energies == (None,)
    assert scan.points[0].converged is False
    assert calc.termination.error_module == "PROPERTIES"


def test_rigid_point_keeps_only_declared_parameters_and_their_sources():
    calc = read(
        [
            "*** Parameter Scan Calculation ***",
            "ROH: range=0.95..1.05 steps=2",
            "AHOH: range=100..110 steps=2",
            "TRAJECTORY STEP 1",
            "Time: 0.2",
            "AHOH: 100",
        ]
    )
    (point,) = calc.find_all(RigidScanPoint)
    (angle,) = point.parameters
    assert angle.coordinate == Parameter("AHOH") and angle.source.start.line == 6
    assert point.values == (None, angle)
    assert point.coordinates == (None, 100)


@pytest.mark.parametrize(
    "name, axes, last_energy",
    [
        ("rigid-scan", {"ROH": (0.95, 1.0, 1.05)}, -74.959755784554),
        (
            "rigid-scan-grid",
            {"ROH": (0.95, 1.05), "AHOH": (100, 105, 110)},
            -74.956200751887,
        ),
        (
            "rigid-scan-3d",
            {"ROH": (0.95, 1.05), "R2": (1.00, 0.96), "AHOH": (100, 110)},
            -74.956200751387,
        ),
    ],
)
def test_rigid_scans_have_direct_evaluations_in_declared_parameter_order(
    logs, name, axes, last_energy
):
    (scan,) = read(logs / f"{name}.out").children
    assert isinstance(scan, RigidScan) and scan.done
    assert [a.coordinate for a in scan.axes] == [Parameter(k) for k in axes]
    for axis, values in zip(scan.axes, axes.values(), strict=True):
        assert (axis.start, axis.end) == (values[0], values[-1])
        assert axis.steps == len(values)
    expected = tuple(product(*axes.values()))
    assert scan.expected_points == len(scan.points) == len(expected)
    assert scan.profile().coordinates == expected
    assert scan.profile().energies[-1] == last_energy
    for point, coordinates in zip(scan.points, expected, strict=True):
        assert isinstance(point, RigidScanPoint) and point.scf.converged
        assert tuple(v.coordinate for v in point.values) == tuple(
            axis.coordinate for axis in scan.axes
        )
        assert tuple(v.value for v in point.values) == coordinates
        assert point.geometry.symbols == ("O", "H", "H")
        oxygen, h1, h2 = point.geometry.coordinates
        assert dist(oxygen, h1) == pytest.approx(coordinates[0], abs=1e-6)
        second_bond = coordinates[1] if "R2" in axes else 0.96
        assert dist(oxygen, h2) == pytest.approx(second_bond, abs=1e-6)


@pytest.mark.parametrize(
    "name, expected, observed, selected, fixed",
    [("scants", 5, 4, 3, -179.9999), ("scants-full", 3, 3, 2, -179.999)],
)
def test_scants_selection_is_based_on_orca_message(
    logs, name, expected, observed, selected, fixed
):
    path = logs / f"{name}.out"
    calc = read(path)
    scan, refinement, ts = calc.children
    assert isinstance(scan, ScanTS) and isinstance(ts, TSOptimization)
    assert scan.expected_points == expected and len(scan.points) == observed
    assert scan.refinement is refinement and scan.ts_optimization is ts
    assert scan.done and scan.passed_maximum
    assert scan.stopped_early == (expected > observed)
    assert isinstance(refinement, TSRefinement) and refinement.converged
    assert ts.converged
    assert scan.selected_point_number == selected
    assert scan.selected_point is scan.points[selected - 1]

    (original,) = scan.points[selected - 1].fixed_coordinates
    (target,) = refinement.fixed_coordinates
    coordinate = target.coordinate
    assert coordinate == original.coordinate == scan.axes[0].coordinate
    assert original.value == -180.0 and not ts.fixed_coordinates
    assert (coordinate.kind, coordinate.atoms) == ("dihedral", (3, 2, 1, 0))
    assert (target.value, coordinate.unit) == (fixed, "degree")
    assert "Using    Dihedral" in path.read_text().splitlines()[
        target.source.start.line - 1
    ]


def test_scants_edge_keeps_only_the_observed_scan(logs):
    calc = read(logs / "scants-edge.out")
    (scan,) = calc.children
    assert scan.done and type(scan) is RelaxedScan
    assert calc.termination.error_module == "ScanTSRun"


def test_scants_links_the_selected_point_as_soon_as_orca_reports_it(logs, feed_until):
    parser = Parser()
    lines = iter((logs / "scants.out").read_text().splitlines(keepends=True))
    calc = feed_until(parser, lines, "RELAXED SURFACE SCAN STEP")
    (scan,) = calc.children
    assert type(scan) is RelaxedScan and not scan.passed_maximum
    feed_until(parser, lines, "already beyond the maximum")
    assert isinstance(scan, ScanTS) and scan.passed_maximum
    assert scan.refinement is scan.ts_optimization is None
    feed_until(parser, lines, "REFINING TS GUESS STRUCTURE")
    end = scan.end
    assert end is not None and scan.refinement is calc.children[1]
    assert scan.ts_optimization is None
    feed_until(parser, lines, "TS OPTIMIZATION")
    ts = scan.ts_optimization
    assert ts is calc.children[2] and scan.selected_point is None
    feed_until(parser, lines, "Choosing refined structure of point")
    assert scan.end == end
    assert scan.selected_point is scan.points[2]
    assert not ts.cycles and ts.end is None


def test_scants_preserves_unresolved_selection_across_resume(logs, feed_until):
    parser = Parser()
    lines = iter((logs / "scants.out").read_text().splitlines(keepends=True))
    feed_until(parser, lines, "TS OPTIMIZATION")
    resumed = Parser.restore(parser.checkpoint())
    calc = resumed.feed(
        "Choosing refined structure of point 99 as initial guess for the TS optimization"
    )
    scan, refinement, ts = calc.children
    assert scan.refinement is refinement and scan.ts_optimization is ts
    assert scan.selected_point_number == 99 and scan.selected_point is None
    (result,) = check(calc).by_code("scants.selection")
    assert result.passed is False and result.node_id == ts.id
    assert result.evidence[0].source == scan.sources["selected_point_number"]


def test_scants_refinement_is_evidence_even_without_maximum_marker(logs, feed_until):
    parser = Parser()
    output = (logs / "scants-full.out").read_text().splitlines(keepends=True)
    lines = (line for line in output if "already beyond the maximum" not in line)
    calc = feed_until(parser, lines, "RELAXED SURFACE SCAN DONE")
    (original,) = calc.children
    assert type(original) is RelaxedScan
    feed_until(parser, lines, "REFINING TS GUESS STRUCTURE")
    assert isinstance(original, ScanTS) and original.refinement is calc.children[1]
    parser.extend(lines)
    parser.finish()
    scan, refinement, ts = calc.children
    assert not scan.passed_maximum
    assert scan.refinement is refinement and scan.ts_optimization is ts
    assert scan.selected_point is scan.points[1]
    assert check(calc).ok


def test_scants_prefix_after_refinement_can_be_closed_or_resumed(logs):
    lines = (logs / "scants.out").read_text().splitlines(keepends=True)
    stop = next(i for i, line in enumerate(lines) if "TS OPTIMIZATION" in line)
    parser = Parser()
    parser.extend(lines[:stop])
    resumed = Parser.restore(parser.checkpoint())
    scan, refinement = parser.finish().children
    assert scan.refinement is refinement and refinement.converged
    assert scan.ts_optimization is None

    resumed.extend(lines[stop:])
    scan, refinement, ts = resumed.finish().children
    assert scan.refinement is refinement and scan.ts_optimization is ts
    assert scan.selected_point is scan.points[2]
