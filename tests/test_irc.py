import pytest

from orca_parse import read
from orca_parse.calculations.irc.model import IRC
from orca_parse.calculations.irc.trajectory import attach_irc_trajectory
from orca_parse.calculations.vibrations.model import Frequencies, Hessian


@pytest.mark.parametrize(
    "name, expected",
    [
        ("irc-both", [("forward", 5, True), ("backward", 5, True)]),
        ("irc-num", [("forward", 5, True), ("backward", 6, False)]),
        ("irc-offset", [("forward", 9, False), ("backward", 9, True)]),
        ("irc-forward", [("forward", 5, True)]),
        ("irc-down", [("downhill", 2, False)]),
    ],
)
def test_each_irc_branch_has_its_own_steps_and_convergence(logs, name, expected):
    path = logs / f"{name}.out"
    calc = read(path)
    text = path.read_text(newline="")
    engrad, irc = calc.children
    assert engrad.method == "engrad" and isinstance(irc, IRC)
    assert not calc.find_all(Frequencies)
    assert len(irc.children_of(Hessian)) == (0 if name == "irc-down" else 1)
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
                *step.coordinates,
            )
    if name == "irc-both":
        branch = irc.branches[0]
        step = branch.steps[-1]
        assert (step.energy, step.relative_energy) == (-55.455416, -11.139066)
        assert (step.max_gradient, step.rms_gradient) == (0.000749, 0.000381)
        assert step.coordinates == (1.03, 239.99)
        assert branch.coordinate_labels == ("B(H 1,N 0)", "A(H 1,N 0,H 2)")
    if name == "irc-forward":
        assert irc.branches[0].steps[-1].coordinates == ()


def test_attach_branch_trajectory_preserves_rounded_output_energy_and_xyz_source(logs):
    _, irc = read(logs / "irc-both.out").children
    forward, backward = irc.branches
    path = logs / "irc-both_IRC_F_trj.xyz"
    attach_irc_trajectory(forward, path)
    first = forward.steps[0]
    assert first.energy == -55.439565
    assert first.xyz_energy == -55.439565125881
    assert first.geometry.coordinates[0] == (0, 0, -0.017958)
    assert first.geometry.atoms[0].source.start.source == str(path)
    assert backward.steps[0].geometry is None


@pytest.mark.parametrize(
    "name", ["irc-both", "irc-num", "irc-offset", "irc-forward", "irc-down"]
)
def test_xyz_branch_alignment_including_limits(logs, name):
    _, irc = read(logs / f"{name}.out").children
    for branch in irc.branches:
        letter = branch.direction[0].upper()
        attach_irc_trajectory(branch, logs / f"{name}_IRC_{letter}_trj.xyz")
        for step in branch.steps:
            assert step.geometry.symbols == ("N", "H", "H", "H")
            assert step.xyz_energy == pytest.approx(step.energy, abs=5e-7)
