import pytest

from orca_parse import read
from orca_parse.calculations.vibrations.model import Frequencies, Hessian


@pytest.mark.parametrize(
    "name, method, vibrations",
    [
        ("freq", "freq", [-1117.83, 1852.01, 1852.05, 4085.86, 4427.50, 4427.52]),
        ("numfreq", "numfreq", [2040.88, 3603.82, 4770.15]),
        ("opt-freq", "freq", [2169.84, 4139.58, 4390.62]),
        ("opt-freq-dft", "freq", [1637.71, 3787.17, 3882.18]),
    ],
)
def test_frequency_stage_and_local_mode_numbers(logs, name, method, vibrations):
    _, frequencies = read(logs / f"{name}.out").children
    assert isinstance(frequencies, Frequencies)
    assert frequencies.method == method
    assert frequencies.modes_complete
    expected = [0.0] * 6 + vibrations
    assert [m.number for m in frequencies.modes] == list(range(len(expected)))
    assert [m.frequency for m in frequencies.modes] == expected
    imaginary = [6] if name == "freq" else []
    assert [m.number for m in frequencies.modes if m.imaginary] == imaginary
    assert [m.number for m in frequencies.imaginary_modes] == imaginary


def test_numerical_frequencies_follow_engrad(logs):
    engrad, frequencies = read(logs / "numfreq.out").children
    assert engrad.method == "engrad"
    assert engrad.gradient.norm == 0.1301401310
    assert frequencies.method == "numfreq"


@pytest.mark.parametrize(
    "name, energy",
    [("opt-freq", -74.965901192192), ("opt-freq-dft", -76.321842865713)],
)
def test_frequencies_follow_the_final_optimization_energy(logs, name, energy):
    opt, frequencies = read(logs / f"{name}.out").children
    assert opt.converged
    assert opt.final_evaluation.energy == energy
    assert frequencies.method == "freq"


def test_initial_hessian_does_not_fulfil_final_frequency_stage(logs):
    limited = read(logs / "optts-maxiter.out")
    (opt,) = limited.children
    assert not limited.find_all(Frequencies)
    assert len(opt.cycles) == 2 and opt.converged is False
    (initial,) = opt.cycles[0].children_of(Hessian)
    assert initial.imaginary_modes[0].frequency == -1000.28

    success = read(logs / "optts-freq.out")
    opt, final = success.children
    assert opt.converged and opt.role == "transition_state"
    assert len(opt.cycles) == 3
    (initial,) = opt.cycles[0].children_of(Hessian)
    assert initial.imaginary_modes[0].frequency == -1000.28
    (imaginary,) = final.imaginary_modes
    assert imaginary.frequency == -1081.22
    assert final.modes_complete


def test_thermochemistry_keeps_three_conditions_and_positive_entropy_term(logs):
    _, frequencies = read(logs / "freq.out").children
    sections = frequencies.thermochemistry
    assert [t.temperature for t in sections] == [250, 298.15, 350]
    assert [t.gibbs_free_energy for t in sections] == [
        -55.413609,
        -55.41696389,
        -55.42068740,
    ]
    assert [t.enthalpy for t in sections] == [-55.39647779, -55.39586604, -55.39520312]
    assert [t.entropy_term for t in sections] == [0.01713121, 0.02109785, 0.02548429]
    for section in sections:
        assert section.pressure == 1
        assert section.zpe == 0.03791995
        expected_entropy = section.entropy_term / section.temperature
        assert section.entropy == pytest.approx(expected_entropy)


def test_ir_intensities_are_matched_by_number_in_their_own_stage(logs):
    _, freq = read(logs / "freq.out").children
    assert [m.ir_intensity for m in freq.modes[6:]] == [None, 9.97, 9.98, 0, 7.15, 7.15]
    _, numerical = read(logs / "numfreq.out").children
    assert [m.ir_intensity for m in numerical.modes[6:]] == [9.18, 30.81, 27.37]
