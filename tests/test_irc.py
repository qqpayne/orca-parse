from io import StringIO

import pytest

from orca_parse import Parser, read
from orca_parse.calculations.irc.model import IRC
from orca_parse.calculations.irc.trajectory import attach_irc_trajectory
from orca_parse.calculations.vibrations.model import Frequencies, Hessian


@pytest.mark.parametrize(
    "name, expected",
    [
        ("irc-both", [("forward", 5, True), ("backward", 5, True)]),
        ("irc-num", [("forward", 5, True), ("backward", 5, True)]),
        ("irc-offset", [("forward", 6, True), ("backward", 6, True)]),
        ("irc-forward", [("forward", 5, True)]),
        ("irc-down", [("downhill", 2, False)]),
    ],
)
def test_each_irc_branch_has_its_own_steps_and_convergence(logs, name, expected):
    path = logs / f"{name}.out"
    calc = read(path)
    text = path.read_text(newline="")
    engrad, *frequencies, irc = calc.children
    assert engrad.method == "engrad" and isinstance(irc, IRC)
    assert len(frequencies) == (0 if name == "irc-down" else 1)
    assert all(isinstance(stage, Frequencies) for stage in frequencies)
    assert not irc.children_of(Hessian)
    assert calc.termination.normal
    assert [(b.direction, len(b.steps), b.converged) for b in irc.branches] == expected
    for branch in irc.branches:
        assert [s.number for s in branch.steps] == list(range(len(branch.steps)))
        for step in branch.steps:
            source = step.source
            row = text[source.start.offset : source.end.offset].split()
            assert int(row[0]) == step.number
            assert tuple(map(float, row[1:])) == (
                step.energy,
                step.relative_energy,
                step.max_gradient,
                step.rms_gradient,
                step.max_displacement,
                step.rms_displacement,
                step.displacement,
                *step.coordinates,
            )
    if name == "irc-both":
        branch = irc.branches[0]
        step = branch.steps[-1]
        assert (step.energy, step.relative_energy) == (-55.455420, -11.141321)
        assert (step.max_gradient, step.rms_gradient) == (0.000179, 0.000067)
        assert (step.max_displacement, step.rms_displacement, step.displacement) == (
            0.002007,
            0.001145,
            0.004607,
        )
        assert step.coordinates == (1.03, 240.00)
        assert branch.coordinate_labels == ("B(H 1,N 0)", "A(H 1,N 0,H 2)")
    if name == "irc-forward":
        assert irc.branches[0].steps[-1].coordinates == ()


def test_v7_irc_converges_only_when_a_boundary_is_read(logs, feed_until):
    lines = iter((logs / "irc-both.out").read_text().splitlines(keepends=True))
    parser = Parser()
    calc = feed_until(parser, lines, "-11.141321")
    (irc,) = calc.children_of(IRC)
    (forward,) = irc.branches
    assert forward.converged is None

    checkpoint = parser.checkpoint()
    truncated = Parser.restore(checkpoint).finish()
    (truncated_irc,) = truncated.children_of(IRC)
    assert truncated_irc.branches[0].converged is None

    interrupted = Parser.restore(checkpoint)
    interrupted.feed("\n")
    failed = interrupted.feed("ORCA finished by error termination in IRC\n")
    (failed_irc,) = failed.children_of(IRC)
    assert failed.termination.normal is False
    assert failed_irc.branches[0].converged is None

    feed_until(parser, lines, "BACKWARD IRC")
    forward, backward = irc.branches
    assert forward.converged is True
    assert forward.sources["converged"].start == backward.start
    assert backward.converged is None

    feed_until(parser, lines, "IRC PATH SUMMARY")
    assert backward.converged is True


def test_attach_branch_trajectory_preserves_rounded_output_energy_and_xyz_source(logs):
    (irc,) = read(logs / "irc-both.out").children_of(IRC)
    forward, backward = irc.branches
    path = logs / "irc-both_IRC_F_trj.xyz"
    attach_irc_trajectory(forward, path)
    first = forward.steps[0]
    assert first.energy == -55.438366
    assert first.xyz_energy == -55.438365645932
    assert first.geometry.coordinates[0] == (0, 0, -0.044736)
    assert first.geometry.atoms[0].source.start.source == str(path)
    assert backward.steps[0].geometry is None


@pytest.mark.parametrize(
    "name", ["irc-both", "irc-num", "irc-offset", "irc-forward", "irc-down"]
)
def test_xyz_branch_alignment_including_limits(logs, name):
    (irc,) = read(logs / f"{name}.out").children_of(IRC)
    for branch in irc.branches:
        letter = branch.direction[0].upper()
        attach_irc_trajectory(branch, logs / f"{name}_IRC_{letter}_trj.xyz")
        for step in branch.steps:
            assert step.geometry.symbols == ("N", "H", "H", "H")
            assert step.xyz_energy == pytest.approx(step.energy, abs=5e-7)
