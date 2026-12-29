"""Results common to the ORCA 6.1.1 runs listed in docs/coverage.md."""

from pathlib import Path

import pytest

from orca_parse import check, parse_input, read
from orca_parse.calculations.evaluation.model import SCF, Evaluation
from orca_parse.calculations.vibrations.model import Thermochemistry
from orca_parse.core.report import Status

OUTPUTS = sorted((Path(__file__).parent / "fixtures" / "orca").glob("*.out"))
ERRORS = {
    "opt-scf-maxiter": "LEANSCF",
    "sp-maxiter": "LEANSCF",
    "relaxed-scan-maxiter": "PROPERTIES",
    "scants-edge": "ScanTSRun",
}
LIMITS = {
    "irc-down": "irc.convergence",
    "irc-num": "irc.convergence",
    "irc-offset": "irc.convergence",
    "neb-maxiter": "neb.convergence",
    "opt-maxiter": "optimization.convergence",
    "optts-maxiter": "optimization.convergence",
}


@pytest.fixture(params=OUTPUTS, ids=lambda path: path.stem, scope="module")
def run(request):
    path = request.param
    return path, read(path)


def test_calculation_outcome(run):
    path, calc = run
    assert calc.version == "6.1.1"
    assert calc.termination.error_module == ERRORS.get(path.stem)
    assert calc.termination.normal == (path.stem not in ERRORS)

    report = check(calc, parse_input(path.with_suffix(".inp")))
    if path.stem in ERRORS or path.stem in LIMITS:
        assert report.status == Status.FAIL
        reason = LIMITS.get(path.stem, "orca.termination")
        assert reason in {result.code for result in report.failures}
    else:
        assert report.status == Status.PASS


def test_energies_and_scf_iterations_match_the_log(run):
    path, calc = run
    text = path.read_text(encoding="utf-8", newline="")
    lines = text.splitlines()
    printed = [
        float(line.split()[4])
        for line in lines
        if line.strip().startswith("FINAL SINGLE POINT ENERGY")
    ]
    evaluations = calc.find_all(Evaluation)
    assert [e.energy for e in evaluations if e.energy is not None] == printed

    scfs = calc.find_all(SCF)
    printed_scf = [
        float(line.split()[3])
        for line in lines
        if line.startswith("Total Energy ") and " Eh " in line
    ]
    assert [s.energy for s in scfs if s.energy is not None] == printed_scf
    assert len(scfs) == text.count("SCF CONVERGED AFTER") + text.count(
        "SCF NOT CONVERGED AFTER"
    )
    for scf in scfs:
        assert scf.iterations
        for it in scf.iterations:
            row = text[it.source.start.offset : it.source.end.offset].split()
            assert it.number == int(row[0])
            assert it.energy == float(row[1])


def test_thermochemistry_conditions_match_the_log(run):
    path, calc = run
    temperatures = [
        float(line.split()[-1].removesuffix("K"))
        for line in path.read_text().splitlines()
        if line.strip().startswith("THERMOCHEMISTRY AT")
    ]
    sections = calc.find_all(Thermochemistry)
    assert [section.temperature for section in sections] == temperatures
    for section in sections:
        assert section.pressure is not None and section.zpe is not None
        assert section.enthalpy is not None and section.entropy_term is not None
        assert section.gibbs_free_energy is not None
