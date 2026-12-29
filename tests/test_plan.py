import pytest

from orca_parse import parse_input


@pytest.mark.parametrize(
    "name, expected",
    [
        ("sp", [("evaluation", "sp", None)]),
        ("mp2", [("evaluation", "sp", None)]),
        ("engrad", [("evaluation", "engrad", None)]),
        ("freq", [("frequencies", "freq", None)]),
        ("numfreq", [("frequencies", "numfreq", None)]),
        ("opt-freq-dft", [("optimization", None, None), ("frequencies", "freq", None)]),
        (
            "optts-maxiter",
            [("optimization", None, "transition_state"), ("frequencies", "freq", None)],
        ),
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
    assert [(s.kind, s.method, s.role) for s in plan.stages] == expected
    assert plan.imaginary_modes == (1 if name == "optts-maxiter" else None)
    if name == "freq":
        assert plan.temperatures == (250, 298.15, 350)


def test_input_ignores_comments_and_defaults_to_single_point():
    assert parse_input("! HF STO-3G # OptTS freq") == parse_input("! sp")
    plan = parse_input("# ! OptTS\n! B3LYP\n! tightOPT FReQ # IRC\n")
    assert [s.kind for s in plan.stages] == ["optimization", "frequencies"]
    assert plan.imaginary_modes is None


@pytest.mark.parametrize(
    "name, method, count",
    [
        ("rigid-scan", "rigid", 3),
        ("rigid-scan-3d", "rigid", 8),
        ("relaxed-scan-simultaneous", "relaxed", 2),
        ("relaxed-scan-grid", "relaxed", 4),
        ("scants", "relaxed", 5),
    ],
)
def test_scan_plans_preserve_requested_counts_and_ts_roles(logs, name, method, count):
    plan = parse_input(logs / f"{name}.inp")
    scan, *rest = plan.stages
    assert (scan.kind, scan.method, plan.scan_points) == ("scan", method, count)
    assert [s.role for s in rest] == (
        ["refinement", "transition_state"] if name == "scants" else []
    )


def test_neb_and_irc_plans_require_requested_roles_and_directions(logs):
    stages = parse_input(logs / "neb-ts-preopt.inp").stages
    assert [s.role for s in stages] == ["reactant", "product", None, "transition_state"]
    assert [s.kind for s in stages] == [
        "optimization",
        "optimization",
        "neb",
        "optimization",
    ]
    assert [s.kind for s in parse_input("! NEB-TS").stages] == ["neb", "optimization"]
    assert parse_input("! IRC").directions == ("forward", "backward")
    assert parse_input(logs / "irc-down.inp").directions == ("downhill",)
    assert parse_input(logs / "irc-forward.inp").directions == ("forward",)
    assert parse_input("! irc\n%irc direction backward end").directions == ("backward",)
