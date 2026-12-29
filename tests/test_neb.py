import pytest

from orca_parse import read
from orca_parse.calculations.neb.model import NEB
from orca_parse.nodes import ProductOptimization, ReactantOptimization, TSOptimization


def test_climbing_image_transition_and_path_profile_have_distinct_units(logs):
    (neb,) = read(logs / "neb-ci.out").children
    assert isinstance(neb, NEB)
    assert neb.converged and neb.method == "neb-ci"
    hei, ci = neb.iterations
    assert (hei.number, hei.algorithm, hei.image, hei.role) == (0, "LBFGS", 2, "HEI")
    assert (hei.barrier, hei.max_force, hei.rms_force, hei.path_length) == (
        0.01685,
        0.01638,
        0.005866,
        1.3069,
    )
    assert hei.max_ci_force is None
    assert (ci.barrier, ci.max_force, ci.rms_force, ci.path_length) == (
        0.016527,
        0.001020,
        0.000363,
        1.3453,
    )
    assert (ci.number, ci.role, ci.max_ci_force, ci.rms_ci_force) == (
        1,
        "CI",
        0.000466,
        0.000233,
    )
    assert [image.number for image in neb.profile] == list(range(5))
    assert [(i.distance, i.energy, i.relative_energy) for i in neb.profile] == [
        (0.000, -55.45419, 0.00),
        (0.190, -55.44403, 6.37),
        (0.356, -55.43766, 10.37),
        (0.521, -55.44403, 6.37),
        (0.712, -55.45419, 0.00),
    ]
    peak = neb.profile[2]
    assert (peak.role, peak.max_force, peak.rms_force) == ("CI", 0.00047, 0.00023)


@pytest.mark.parametrize(
    "name, count, converged",
    [
        ("neb", 3, True),
        ("neb-maxiter", 1, False),
    ],
)
def test_regular_neb_can_reach_iteration_limit_and_exit_normally(
    logs, name, count, converged
):
    calc = read(logs / f"{name}.out")
    (neb,) = calc.children
    assert neb.converged is converged
    assert calc.termination.normal
    assert [it.number for it in neb.iterations] == list(range(count))
    assert all(it.role == "HEI" for it in neb.iterations)
    assert len(neb.profile) == 5 and neb.profile[2].role == "HEI"
    assert neb.reactant.coordinates[0] == (0, 0, 0.38)
    assert neb.product.coordinates[0] == (0, 0, -0.38)
    assert len(neb.peak_geometry.atoms) == 4


@pytest.mark.parametrize(
    "name, preopt, iterations", [("neb-ts", False, 2), ("neb-ts-preopt", True, 4)]
)
def test_neb_ts_order_and_following_ts_summary_do_not_overwrite_path(
    logs, name, preopt, iterations
):
    calc = read(logs / f"{name}.out")
    *ends, neb, ts = calc.children
    assert list(map(type, ends)) == (
        [ReactantOptimization, ProductOptimization] if preopt else []
    )
    assert all(o.converged and len(o.cycles) == 4 and o.final_evaluation for o in ends)
    assert neb.converged and len(neb.iterations) == iterations
    assert len(neb.profile) == 5
    assert neb.profile[-1].distance == (0.781 if preopt else 0.712)
    assert isinstance(ts, TSOptimization)
    assert ts.converged and len(ts.cycles) == 2
    assert ts.final_evaluation.scf.converged
