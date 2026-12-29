from itertools import product
from math import dist

import pytest

from orca_parse import read
from orca_parse.calculations.scan.model import RigidScanPoint, Scan


def test_relaxed_scan_nests_independent_optimizations_and_profiles_final_energies(logs):
    (scan,) = read(logs / "relaxed-scan.out").children
    assert isinstance(scan, Scan)
    assert scan.method == "relaxed"
    (axis,) = scan.axes
    assert (axis.kind, axis.atoms, axis.unit) == ("bond", (1, 0), "angstrom")
    assert (axis.start, axis.end, axis.steps) == (0.95, 1.05, 3)
    assert scan.done and scan.expected_points == 3
    assert [len(p.optimization.cycles) for p in scan.points] == [4, 3, 3]
    assert all(p.optimization.converged for p in scan.points)
    assert scan.points[1].optimization.role == "scan_point"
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
    assert tuple(a.kind for a in scan.axes) == kinds
    assert scan.expected_points == len(expected)
    assert scan.profile().coordinates == expected
    for point in scan.points:
        assert point.optimization.converged
        assert point.energy == point.optimization.final_evaluation.energy
        assert point.energy is not None


def test_failed_scan_does_not_fabricate_a_point_energy(logs):
    calc = read(logs / "relaxed-scan-maxiter.out")
    (scan,) = calc.children
    assert not scan.done
    assert scan.expected_points == 3
    assert scan.profile().energies == (None,)
    assert scan.points[0].optimization.converged is False
    assert calc.termination.error_module == "PROPERTIES"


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
    assert scan.method == "rigid" and scan.done
    assert [a.name for a in scan.axes] == list(axes)
    for axis, values in zip(scan.axes, axes.values(), strict=True):
        assert (axis.start, axis.end) == (values[0], values[-1])
        assert axis.steps == len(values)
    expected = tuple(product(*axes.values()))
    assert scan.expected_points == len(scan.points) == len(expected)
    assert scan.profile().coordinates == expected
    assert scan.profile().energies[-1] == last_energy
    for point, coordinates in zip(scan.points, expected, strict=True):
        assert isinstance(point, RigidScanPoint) and point.scf.converged
        assert point.geometry.symbols == ("O", "H", "H")
        oxygen, h1, h2 = point.geometry.coordinates
        assert dist(oxygen, h1) == pytest.approx(coordinates[0], abs=1e-6)
        second_bond = coordinates[1] if "R2" in axes else 0.96
        assert dist(oxygen, h2) == pytest.approx(second_bond, abs=1e-6)


@pytest.mark.parametrize(
    "name, expected, observed, selected",
    [("scants", 5, 4, 3), ("scants-full", 3, 3, 2)],
)
def test_scants_selection_is_based_on_orca_message(
    logs, name, expected, observed, selected
):
    scan, refinement, ts = read(logs / f"{name}.out").children
    assert scan.expected_points == expected and len(scan.points) == observed
    assert scan.done and scan.passed_maximum
    assert scan.stopped_early == (expected > observed)
    assert refinement.role == "refinement" and refinement.converged
    assert ts.role == "transition_state" and ts.converged
    assert ts.selected_point_number == selected
    assert ts.selected_point_id == scan.points[selected - 1].id


def test_scants_edge_keeps_only_the_observed_scan(logs):
    calc = read(logs / "scants-edge.out")
    (scan,) = calc.children
    assert scan.done and not scan.passed_maximum
    assert calc.termination.error_module == "ScanTSRun"
