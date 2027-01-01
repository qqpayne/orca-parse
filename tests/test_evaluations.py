import pytest

from orca_parse import read


@pytest.mark.parametrize("name", ["sp", "engrad"])
def test_hf_geometry_energy_and_dipole(logs, name):
    (evaluation,) = read(logs / f"{name}.out").children
    assert evaluation.method == name
    assert evaluation.geometry.symbols == ("O", "H", "H")
    assert evaluation.geometry.coordinates == (
        (0, 0, 0),
        (0.95, 0, 0),
        (-0.3, 1, 0),
    )
    assert evaluation.scf.energy == -74.95849834952672
    assert evaluation.energy == -74.958498349527
    assert evaluation.dipole.vector == (0.406299511, 0.513111944, 0)
    assert evaluation.dipole.magnitude_au == 0.654494583
    assert evaluation.dipole.magnitude_debye == 1.663593022


def test_scf_algorithm_changes_preserve_one_run_and_three_distinct_energies(logs):
    (sp,) = read(logs / "sp.out").children
    (scf,) = sp.scfs
    assert scf.converged and scf.reported_cycles == 10
    assert [it.number for it in scf.iterations] == list(range(1, 11))
    diis, soscf = scf.iterations[4:6]
    assert diis.algorithm == "DIIS"
    assert (diis.diis_error, diis.damping, diis.max_gradient) == (5.58e-2, 0, None)
    assert soscf.algorithm == "SOSCF"
    assert (soscf.delta_energy, soscf.rms_dp, soscf.max_dp) == (
        -1.43e-2,
        7.73e-4,
        2.97e-3,
    )
    assert (soscf.diis_error, soscf.damping, soscf.max_gradient) == (
        None,
        None,
        1.37e-3,
    )
    assert scf.iterations[-1].energy == -74.9584983492432428
    assert scf.energy == -74.95849834952672
    assert sp.energy == -74.958498349527


def test_engrad_cartesian_gradient_in_printed_units(logs):
    (evaluation,) = read(logs / "engrad.out").children
    assert evaluation.gradient.vectors == [
        (0.088522411, -0.037937991, 0),
        (-0.053710563, -0.018744466, 0),
        (-0.034811849, 0.056682457, 0),
    ]
    assert evaluation.gradient.norm == 0.1301401310
    assert evaluation.gradient.rms == 0.0433800437
    assert evaluation.gradient.maximum == 0.0885224111


def test_failed_scf_keeps_rows_and_orca_conclusion_independently(logs):
    calc = read(logs / "sp-maxiter.out")
    (sp,) = calc.children
    assert sp.energy is None
    assert [it.energy for it in sp.scf.iterations] == [
        -74.8966506619474188,
        -74.9155911854524419,
    ]
    assert sp.scf.reported_cycles == 1
    assert sp.scf.converged is False
    assert calc.termination.normal is False
    assert calc.termination.error_module == "LEANSCF"


def test_energy_terms_distinguish_included_and_external_corrections(logs):
    for name, expected in {
        "b3lyp-d3bj-cpcm": [
            ("CPCM", -0.01044625664043, True),
            ("D3BJ", -0.000574216, False),
        ],
        "pbe0-d4-smd": [
            ("CPCM", -0.01699538353817, True),
            ("SMD CDS", 0.00237269852185, True),
            ("D4", -0.000159972, False),
        ],
        "r2scan-3c": [("D4", -0.000086584, False), ("gCP", 0.001950762, False)],
        "mp2": [("MP2", -0.203587321, False)],
    }.items():
        (sp,) = read(logs / f"{name}.out").children
        assert [
            (t.name, t.value, t.included_in_scf) for t in sp.energy_terms
        ] == expected
        additional = sum(t.value for t in sp.energy_terms if not t.included_in_scf)
        assert abs(sp.scf.energy + additional - sp.energy) < 1e-9
