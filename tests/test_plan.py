import pytest

from orca_parse import nodes, parse_input


@pytest.mark.parametrize(
    "name, expected",
    [
        ("sp", [(nodes.Evaluation, "sp")]),
        ("mp2", [(nodes.Evaluation, "sp")]),
        ("engrad", [(nodes.Evaluation, "engrad")]),
        ("freq", [(nodes.Frequencies, "freq")]),
        ("numfreq", [(nodes.Frequencies, "numfreq")]),
        ("opt-freq-dft", [(nodes.Optimization, None), (nodes.Frequencies, "freq")]),
        ("optts-maxiter", [(nodes.TSOptimization, None), (nodes.Frequencies, "freq")]),
    ],
)
def test_plan_follows_requested_stages_even_if_output_stopped(logs, name, expected):
    path = logs / f"{name}.inp"
    plan = parse_input(path)
    assert (
        plan
        == parse_input(path.read_text())
        == parse_input(path.read_text().splitlines())
    )
    assert [(s.node_type, s.method) for s in plan.stages] == expected
    assert plan.imaginary_modes == (1 if name == "optts-maxiter" else None)
    if name == "freq":
        assert plan.temperatures == (250, 298.15, 350)


def test_input_ignores_comments_and_defaults_to_single_point():
    assert parse_input("! HF STO-3G # OptTS freq") == parse_input("! sp")
    plan = parse_input("# ! OptTS\n! B3LYP\n! tightOPT FReQ # IRC\n")
    assert [s.node_type for s in plan.stages] == [nodes.Optimization, nodes.Frequencies]
    assert plan.imaginary_modes is None


@pytest.mark.parametrize(
    "name, stages, count",
    [
        ("rigid-scan", [nodes.RigidScan], 3),
        ("rigid-scan-3d", [nodes.RigidScan], 8),
        ("relaxed-scan-simultaneous", [nodes.RelaxedScan], 2),
        ("gic-scan", [nodes.RelaxedScan], 10),
        ("relaxed-scan-grid", [nodes.RelaxedScan], 4),
        ("scants", [nodes.RelaxedScan, nodes.TSRefinement, nodes.TSOptimization], 5),
    ],
)
def test_scan_plans_preserve_stages_and_point_counts(logs, name, stages, count):
    plan = parse_input(logs / f"{name}.inp")
    assert [s.node_type for s in plan.stages] == stages
    assert plan.scan_points == count


def test_neb_plan_includes_requested_endpoints(logs):
    stages = parse_input(logs / "neb-ts-preopt.inp").stages
    assert [s.node_type for s in stages] == [
        nodes.ReactantOptimization,
        nodes.ProductOptimization,
        nodes.NEB,
        nodes.TSOptimization,
    ]
    assert [s.node_type for s in parse_input("! NEB-TS").stages] == [
        nodes.NEB,
        nodes.TSOptimization,
    ]


def test_irc_plan_preserves_directions(logs):
    assert parse_input("! IRC").directions == ("forward", "backward")
    assert parse_input(logs / "irc-down.inp").directions == ("downhill",)
    assert parse_input(logs / "irc-forward.inp").directions == ("forward",)
    assert parse_input("! irc\n%irc direction backward end").directions == ("backward",)
